"""The certificate of a v2-compiled run (LINE07-slice D-S6; ADR 0063 D8, ADR 0064 D7, ADR 0065 D11).

**The claim (ADR 0081 D1, D1.1, D2).** `certify` first captures, by value, each non-dormant
point's claimed state from the solver model's evaluation at `x` (signature, T, x's P, each
slot's model, held root and amounts; `ClaimedState`); a capture that raises is
`claim_absent(<refusal>)`. Each claim is bound to `x` and the fresh composition (causes
`nonfinite`, `P`, `T`, `support`, `model`, `root`, then `label` from the fresh rendering) before
anything is evaluated; an unbound claim fails `state_point.<point>` `claim_unbound(<cause>)` and
the point's check (5) rows are `unsupported(claim_unbound)`. A bound point is opened at its
claim (`MaterialModel.open_claimed`: no unrestricted flash, no bracketed search, no Newton step
at `x`), so checks (1), (5), (8), R2 and R3 judge one state, the claim. `claim_override` is the
tests' seam on the captured claims.

The existing `SolutionCertificate` and `grade()` carry D-S6's eight checks, each required; a check
that cannot run is `unsupported` in a required category, so the run grades `UNVERIFIED`. No notice
enters the certificate (ADR 0067 D6). The verifier is handed the run's state `x`, the solver's
material model (only to read the solver-side point values check (2) compares against) and the
solver's `phase_report`; everything it judges it rebuilds itself through `fresh_material` (a fresh
composition from the data lock, ADR 0063 D8) and `fresh_compile` (a fresh compile on it):

1. `residual.<row>`: every compiled row of the fresh compile at `x`, within the policy's row
   tolerance a + r·s of its kind (K04's rule |e| <= a + r s, the policy's `residual_tolerances`);
   after them `specification.<S>` per declared specification (`V2Evidence.specifications`), the
   declared target and tolerance judged by `verify/specification_check.py` (ADR 0065 Amendment
   VR; `residual.<S>#spec` keeps the policy's tolerance, so a declared one can only tighten);
2. `state_point.<point>`: ADR 0081 D3, at each claimed phase (T, P, x_j, model) every output of
   the fresh phase model (`MaterialModel.phase_outputs`) bitwise against the solver's at the
   identical inputs (E-F4-8); the value is the number of differing floats (a dormant point: its
   evaluation's values, as before). A faceless claim (opened at its signature, re-solved by the
   method) also counts each of its T and slot amounts that the fresh evaluation does not hold
   bitwise, so checks (1), (5) and (8) judge one state (STAB1 review should-fix 2). A point
   composed under another method than the revision assigns (`verify/method_assignment.py`; review
   F4 M-2) fails `method_not_assigned(...)` whatever its values;
3. `material_balance.<unit>.<component>`: per balanced unit (one with material inlets and
   outlets), Σ_out n_c − Σ_in n_c from the slots, within K04's flow tolerance; for a unit with
   reactions (ADR 0065 Amendment 9-5) `math.fsum` also takes −ν_c,r·ξ_r of each reaction r in
   which c has a coefficient, ν from the revision's reaction sets (`UnitTerms.reactions`, never
   the unit's declaration), ξ_r = x[`<U>~xi[<r>]`] (`unsupported` when x has no such id);
4. `energy_balance.<unit>` and `.overall` (`verify/energy_check.py`), Ḣ = ṁ ĥ from the slots;
   `unsupported` when the policy carries no `energy_check`;
5. `phase_admissibility.<point>.*` (`verify/phase_check.py`) on the claim's floats as given (ADR
   0081 D4: T, P, each slot's amounts and root; no point opened for it), judged on a fresh
   composition; a PH point's spec tolerance is τ_E of its unit, a PS point's τ_E / T (ADR 0064
   Amendment 1 D7), its target from `x`; without τ_E the row is `unsupported`; a βP point's
   spec is β* from `x` within `KIND_TOLERANCE["molar_flow"]` (W3 rulings §17.7); a dormant point
   (its amounts in `x` all exactly 0.0) is `not_applicable(ZERO_FLOW)`, unopened;
   with a `phase_report`, `phase_admissibility.phase_report` then reconciles its ids with the
   compiled points (ADR 0064 Amendment VR, D7): an entry for a point not compiled or dormant in
   `x` is unaccounted for, the value is their count at tolerance 0 (a compiled active point with
   no entry stays `unsupported("no phase_report entry")`; without closure no row is written);
6. `stream_point.<connection>` (`verify/stream_point.py`) for every material connection; one
   composed under another method than its producer's in the revision fails as in (2);
7. the units' one-sided checks (`std.turbine`: `bounds_and_domain.<unit>.p_out` P_spec <= P_I,
   `bounds_and_domain.<unit>.work` W <= 0 within its work row's tolerance (F6-SAT-F2),
   `bounds_and_domain.<unit>.efficiency` 0 < eta <= 1 judged exactly as v1's (review F6F8-slice
   F-3), `phase_admissibility.<unit>.inlet` closed `inadmissible_phase(inlet, LIQUID)` when the
   verifier's `<unit>#in` holds LIQUID); then per unit with reactions
   `bounds_and_domain.<unit>.outlet_amounts` (Amendment 9-5), max(0, −min) over its outlets'
   carried amounts, within K04's flow tolerance;
   At a point with a `basis` (ADR 0082 D1; X13-spec section 4) `verify/reaction_check.py` adds
   `conserved_balance.<unit>.*`, `reaction_equilibrium.<unit>.*` and `reaction_support.<unit>`,
   check (5) takes the amounts its reactions leave, and check (3) of a unit that conserves the
   elements only is per element;
8. the v1 regularity screen (`verify/regularity.screen`) of the fresh Jacobian at `x`, scaled by
   the run's row and column nominals.

Zero-flow forms (ruling LINE07-F6-cert, R1, R2, R4 to R7, R9). Checks (1) and (8) judge the
system `S(x)` of the forms the verifier selects from `x` itself: a port-triggered form is present
iff every amount on its port is `_dormant`; a `phase_inactive` form iff the fresh signature of its
point (opened by check (2)) lacks its slot. A selected form's swapped row keeps its check at its
place (judged as declared when the unit's own row, reason `zero_flow_conflict(<row>)` on failure;
`not_applicable(ZERO_FLOW)` when a specification's row, sheet C5), and its label row
`x[target] - x[source]` (or `- 0.0`) follows it, judged at the run's `label_tolerance`; check (8)
screens the Jacobian with each swapped row replaced in place by its label row's entries, scaled by
`label_nominal`. After check (2), `phase_admissibility.<instance>.zero_flow_form.<form>` compares
the run's claim (`V2Evidence.claimed`; an unclaimed form is `absent`) with the selection; it is
written when either side is `present`, and a mismatch fails it. The verifier never reads the run's
problem object or the compile's form values; it shares `units_v2.forms.LabelRow` (the declared
label row) with the run.

Routed outlets (ruling LINE07-F6-cert R3, R6 to R8, R10; CERT-2). Each routed instance, in the
fresh compile's order, is routed from `x`: `discover` on the fresh model at the point's inputs
(the claim's answer at its opening, ADR 0081 D2; no flash) and `units_v2.routing.route` over
each phase's id, family, character, q and 1/v. Each routed row
`<instance>.route_<port>_<k>` is `x[port_k] - sum_{p in port} n_p,k` (from +0.0, assignment
order, check (2)'s stored evaluation's per-slot amounts at the fresh signature's slot), its
Jacobian row `+1` at the port's amount and `-dn_p,k/d(inputs)` at the point's inputs, replacing
the declared row in check (1) and in check (8)'s matrix. Each routed enthalpy row
(`FreshCompile.routed_enthalpy`, std.flash's `fls_h_<port>`, declared `ṁ_port ĥ_port`) gets
`- sum_{p in port} n_p h_p` added to its declared value and `-(h dn + n dh)` to its declared row,
n_p, h_p and their rows by slot from the stored evaluation's channels (`phase_amounts`,
`phase_enthalpies`; LINE07-X08 round 2, ruling 1), unless a form swaps it (DECISION F6-W5b4b-1). A
phase the fresh signature lacks (`routing_phase_not_open(<phase>)`) or a refused `discover`
fails every routed row of the instance, and check (8) is `INCONCLUSIVE(routing_undetermined)`. A
dormant point (R10) is neither discovered nor evaluated: every port empty, each routed row
`x[port_k] - 0.0`. After the form checks, `phase_admissibility.<instance>.phase_routing` compares
the run's claimed rendering with `Assignment.render()` of the verifier's own routing (a mismatch
fails it; flagged `near_threshold` when the verifier's `route` flags the instance; `dormant` at a
dormant point; `unsupported(routing_undetermined)` when R3 cannot route). Limitation: the
verifier reuses `units_v2.routing.route`, D9's rule itself, as the run does; E-F6-10's registered
vectors check that function independently.

Controllers (ADR 0065 D10, Q5.R9; `verify/v2_controller.py`). The claimed `controller_regime` of a
`std.pid` chooses its row: the declared `<pid>.pid`, or a saturated claim's `<pid>.<regime>` in its
place in check (1) and in check (8)'s matrix, at the run's `label_tolerance` and `label_nominal`.
After the routing checks, `phase_admissibility.<pid>.controller_regime` judges the claim at `x`.

Heat connections (ADR 0065 D11, Q5.R10; `verify/v2_heat.py`). After check (6), one
`heat_direction.<connection>` per `heat-v1` connection between two heat ports: the source side is
not wholly colder than the sink side, the direction from the sign of the connection's Q.

Probes (ADR 0065 D10; `verify/v2_signal.py`). After check (1)'s `specification.<S>` rows, one row
`signal.<c>` per signal connection from a probe: x[`<c>~s`] against the verifier's own reading of
the probed quantity, the connections as written. A run without a probe has none.

Parameter sinks (ADR 0065 D10; `verify/v2_sink.py`). Then one row `sink.<c>` per signal connection
into a unit's parameter: the unit's rows against those of a second fresh compile that holds the
parameter at x[`<c>~s`]. A run without such a connection has neither.

The audit (ADR 0081 D6; `certify(..., audit=True)` only: on request, in two CI tests and at each
release candidate's preflight, never in a default run). After the default checks, on a third
fresh composition: per non-dormant point `audit.rediscovery.<point>` (the point opened by the
unrestricted flash at x against the claim, `verify/audit.py`), `audit.stability.<point>` and
`audit.scan.<point>` (`verify/phase_check.audit_checks`), and per source-(a)/(b) connection
`audit.stream_point.<connection>` (the re-flash against the derived state, the saturation class
apart). The default rows are not touched; the audit adds ids only.
"""

from __future__ import annotations

import functools
import math
import struct
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final, Literal, NamedTuple, cast

import numpy as np
import scipy.sparse as sp

from openflowsheet.canonical import state_sha256
from openflowsheet.compile.spec import BlockFailedError, DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import (
    ClaimedSlot,
    ClaimedState,
    ClaimNotRenderedError,
    MaterialModel,
    PointEvaluation,
    StatePointRefusedError,
)
from openflowsheet.material.scales import EnergyScales, energy_tolerance
from openflowsheet.methods.phase_model import PhaseModelEvaluator, held_root
from openflowsheet.phase.labels import candidates_of
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2.routing import Phase, route
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.verify import (
    STATEMENTS,
    CheckResult,
    Limitation,
    dormant,
    evaluated,
    unsupported,
)
from openflowsheet.verify.audit import on_branches, rediscovery_check, state_of, stream_check
from openflowsheet.verify.claimed_phase import LN_PHI, read_claim
from openflowsheet.verify.energy_check import StreamEnergy, UnitEnergy, energy_checks
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.method_assignment import MethodAssignment, mismatch
from openflowsheet.verify.phase_check import PhasePoint, audit_checks, phase_check
from openflowsheet.verify.phase_check_saturated import _saturated_pair
from openflowsheet.verify.phase_report import PhaseReport
from openflowsheet.verify.plug_flow_check import (
    PlugPath,
    PlugUnit,
    discretisation_check,
    isothermal_check,
    node_inputs,
    outlet_extents,
)
from openflowsheet.verify.rate_check import (
    KineticUnit,
    RateTerms,
    rate_checks,
    rest_checks,
    wanted,
)
from openflowsheet.verify.reaction_check import (
    Conserved,
    ConservedLaw,
    Records,
    claimed_mixture,
    conserved_law,
    equilibrium_checks,
    formable,
    inlets_of,
)
from openflowsheet.verify.regularity import RegularityEvidence, screen
from openflowsheet.verify.specification_check import (
    Jacobian,
    corrected_value,
    own_value_checks,
    specification_checks,
)
from openflowsheet.verify.stream_point import (
    SourceSlot,
    StreamPoint,
    StreamPointInput,
    StreamSource,
    rediscovered,
    reflash,
    stream_point_checks,
)
from openflowsheet.verify.v2_controller import Controllers, RegimeRow
from openflowsheet.verify.v2_energy import HEAT, WORK, connected_inputs
from openflowsheet.verify.v2_heat import HeatInterval, HeatReads, heat_direction_checks
from openflowsheet.verify.v2_row_tolerance import compared_tolerances, raised_tolerances
from openflowsheet.verify.v2_signal import Solved, signal_checks
from openflowsheet.verify.v2_sink import Pin, pins, sink_checks
from openflowsheet.verify.verdict import CheckPolicy, SolutionCertificate, grade

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider
    from openflowsheet.methods.native import NativeProvider
    from openflowsheet.units_v2.compile import CompiledUnitsV2

__all__ = ["ClaimOverride", "FreshCompile", "StreamSlots", "UnitTerms", "V2Evidence", "certify"]

_TURBINE: Final = "std.turbine"
#: ADR 0065 D9's attempt-signature coordinate of a routed instance (R7).
_ROUTING: Final = "phase_routing"
#: Check (5)'s rows, in order (`phase_check`), each `unsupported` at a point without a bound
#: claim (ADR 0081 D1, D1.1).
_PHASE_ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")

#: A row the verifier evaluates in a declared row's place: a form's label row or a saturated
#: controller's (`v2_controller.Controllers.rows`).
type _Swap = zero_flow.LabelRow | RegimeRow

#: ADR 0081 D1's claim-override seam (tests only): handed the captured claims by point (a
#: `ClaimedState`, or a capture's refusal as its message; dormant points absent) after the
#: capture and before any check, it returns the claims the verifier judges.
type ClaimOverride = Callable[[Mapping[str, ClaimedState | str]], Mapping[str, ClaimedState | str]]


@dataclass(frozen=True)
class StreamSlots:
    """One material connection's variables: carried amounts (component order), ĥ and P, its
    components' molar masses (kg/mol) and its producer side's `state_point` key (F4-BND D3)."""

    connection: str
    components: tuple[str, ...]
    amounts: tuple[str, ...]
    h: str
    pressure: str
    molar_masses: tuple[float, ...]
    substream: str


@dataclass(frozen=True)
class UnitTerms:
    """One instance as the balances read it: inlet and outlet connections, the owned variables
    that are work and heat into the fluid (its unconnected energy ports'; `V2Evidence.energies`
    holds the connected ones), its numeric parameters (SI) by name."""

    instance: str
    model_id: str
    inlets: tuple[str, ...]
    outlets: tuple[str, ...]
    works: tuple[str, ...] = ()
    duties: tuple[str, ...] = ()
    parameters: Mapping[str, float] | None = None
    #: ADR 0065 Amendment 9-5: per reaction its extent's variable id and ν by component (the
    #: doubles p / q of the revision's reaction set, non-zero only); `()` without reactions.
    reactions: tuple[tuple[str, Mapping[str, float]], ...] = ()
    #: ADR 0065 D10: each parameter a signal sinks into -> the signal's variable `<c>~s`.
    sunk: Mapping[str, str] = field(default_factory=dict)
    #: Its choice parameters' strings by name (`std.pid`'s `action`, read by `v2_controller`).
    choices: Mapping[str, str] = field(default_factory=dict)
    #: ADR 0065 D11: each heat port's temperature interval, by port (its manifest's `heat_ports`).
    heat_ports: Mapping[str, HeatInterval] = field(default_factory=dict)
    #: ADR 0082 D1: what its points at chemical equilibrium conserve; `None` without one.
    conserved: Conserved | None = None
    #: ADR 0082 D6: its reactions' rates (V6), judged at its point `rx`; `()` without them.
    rates: tuple[RateTerms, ...] = ()
    #: ADR 0082 D3: a plug-flow reactor's nodes (V7); `None` for any other unit.
    path: PlugPath | None = None
    #: X27: what an external unit conserves, each row with its coefficient per component; `()` for
    #: any other unit.
    external: tuple[tuple[str, Mapping[str, float]], ...] = ()

    @property
    def balanced(self) -> bool:
        return bool(self.inlets) and bool(self.outlets)

    def parameter(self, name: str, x: Mapping[str, float]) -> float:
        """The parameter `name` at `x`: its signal's value where one sinks into it (D10)."""
        signal = self.sunk.get(name)
        return (self.parameters or {})[name] if signal is None else x[signal]


@dataclass(frozen=True)
class FreshCompile:
    """A fresh compile on a fresh material model: the compiled problem, its backend, each
    zero-flow form's declared trigger by (instance, form) (ruling LINE07-F6-cert §5) and each
    routed instance's routed enthalpy rows, port -> compiled row id (the unit's
    `routed_enthalpy_rows`, DECISION F6-W5b4a-2; DECISION F6-W5b4b-1)."""

    compiled: CompiledUnitsV2
    backend: Any
    triggers: Mapping[tuple[str, str], tuple[str, ...]]
    routed_enthalpy: Mapping[str, Mapping[str, str]]


@dataclass(frozen=True)
class V2Evidence:
    """What the verifier is handed (module docstring)."""

    variable_ids: tuple[str, ...]
    x: tuple[float, ...]
    row_tolerance: Mapping[str, float]
    #: The policy's tolerance of each row's kind: `row_tolerance`'s, except for a row with its own.
    kind_tolerance: Mapping[str, float]
    row_nominal: Mapping[str, float]
    column_nominal: Mapping[str, float]
    solver_model: MaterialModel
    #: Per compiled point: its D2 spec as the material model's, its inputs' variable ids.
    points: Mapping[str, tuple[tuple[tuple[str, str], tuple[str, str]], tuple[str, ...]]]
    units: tuple[UnitTerms, ...]
    streams: tuple[StreamSlots, ...]
    energy: EnergyScales | None
    phase_report: PhaseReport | None
    fresh_material: Callable[[], tuple[MaterialModel, ComposedProvider | NativeProvider]]
    fresh_compile: Callable[[tuple[MaterialModel, ComposedProvider | NativeProvider]], FreshCompile]
    model_version: str
    constants_sha256: str
    policy_id: str
    outcome: str
    #: The run's last-attempt `zero_flow_form`, `phase_routing` and `controller_regime` signature
    #: entries `(coordinate, subject, rendering)`; `()` for a state no contract solved (R7).
    claimed: tuple[tuple[str, str, str], ...]
    #: Each label row's and each saturated controller row's residual tolerance and nominal, by row
    #: id, for the kinds the policy carries (R5; a missing kind is left out).
    label_tolerance: Mapping[str, float]
    label_nominal: Mapping[str, float]
    #: The revision document's `specifications` list as written (VR-3, ADR 0065 Amendment VR):
    #: check (1)'s `specification.<S>` rows read the declared targets and tolerances from it.
    specifications: Sequence[Mapping[str, Any]]
    #: The revision document's `property_methods` and `connections` as written (review F4 M-2):
    #: which method each point and stream is to be evaluated by (`MethodAssignment`).
    property_methods: Mapping[str, Any]
    connections: Sequence[Mapping[str, Any]]
    #: The revision document's signal connections as written (ADR 0065 D10): a specification sink
    #: makes the specification's target its signal's `<c>~s`.
    #: ADR 0082 D6: each (instance, reaction) the run gives the notice `reaction_at_rest`.
    resting: frozenset[tuple[str, str]] = frozenset()
    signals: Sequence[Mapping[str, Any]] = ()
    #: The revision's energy connections as written (D10; `verify.v2_energy`).
    energies: Sequence[Mapping[str, Any]] = ()
    #: A fresh compile with each parameter sink's parameter a constant (`v2_sink.pins`, by
    #: connection) and none sunk; read only for a revision with one.
    pinned_compile: (
        Callable[
            [tuple[MaterialModel, ComposedProvider | NativeProvider], Mapping[str, Pin]],
            FreshCompile,
        ]
        | None
    ) = None


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _total(values: Sequence[float]) -> float:
    """Σ values from +0.0 in order (the material model's `_sum`)."""
    total = 0.0
    for value in values:
        total += value
    return total


def _off_claim(claim: ClaimedState, evaluation: PointEvaluation) -> int:
    """A faceless claim's floats (T, then each slot's amounts in signature order) that the fresh
    evaluation at the claim's signature does not hold bitwise, a length difference counting
    each missing float (STAB1 review should-fix 2)."""
    claimed = [claim.temperature, *(a for slot in claim.slots for a in slot.n)]
    slots = evaluation.phase_amounts
    if len(slots) != len(claim.slots) and len(evaluation.phase_models) == len(slots):
        # F6GAP rulings §2.4 item 1: the slot the opening re-created at a βP edge (a family
        # the claim does not name, every amount +0.0) holds no claimed float
        slots = tuple(
            n
            for n, model in zip(slots, evaluation.phase_models, strict=True)
            if model in claim.signature or any(_bits(a) != _bits(0.0) for a in n)
        )
    found = [evaluation.temperature, *(a for n in slots for a in n)]
    return sum(_bits(a) != _bits(b) for a, b in zip(claimed, found, strict=False)) + abs(
        len(claimed) - len(found)
    )


def _evaluated_slot(claim: ClaimedState, evaluation: PointEvaluation, j: int) -> int:
    """The evaluation's slot of the claim's slot `j`: `j`, except where the opening re-created
    an unclaimed empty slot at a βP edge (F6GAP rulings §2.4 item 1), then the slot of the
    claimed family."""
    if len(evaluation.phase_amounts) == len(claim.slots):
        return j
    return evaluation.phase_models.index(claim.signature[j])


def _fractions(n: Sequence[float]) -> tuple[float, ...]:
    """x_j = n_j / Σ n_j (ADR 0081 D3's claimed composition)."""
    total = _total(n)
    return tuple(a / total for a in n)


def _on_branches(
    face: PhaseModelEvaluator | None, claim: ClaimedState, found: ClaimedState | str
) -> tuple[ClaimedState, ClaimedState | str]:
    """D6's two states with each side's held roots as the branches they read at its own state
    (`verify.audit.on_branches`, W3 rulings §16.3); a refusal leaves both as they are."""
    if isinstance(found, str):
        return claim, found
    return on_branches(face, claim), on_branches(face, found)


def _dormant(values: Sequence[float]) -> bool:
    """ADR 0065 D6/D7's exact dormancy of the amounts `values`: non-empty and every value `==
    0.0` (so `-0.0` is dormant and NaN never is)."""
    return bool(values) and all(value == 0.0 for value in values)


def _label_entries(swaps: Mapping[int, _Swap]) -> list[tuple[int, str, float]]:
    """R6: the label rows' Jacobian entries `(row index, variable, value)`, in row order."""
    entries = []
    for at, label in sorted(swaps.items()):
        entries.append((at, label.target, 1.0))
        if label.source is not None:
            entries.append((at, label.source, -1.0))
    return entries


@dataclass(frozen=True)
class _Route:
    """R3, R10: one routed instance at `x`. `rendering` is the verifier's `Assignment.render()`
    (`None` when dormant or undetermined); `reason` says why the routing is undetermined;
    `rows` holds each routed row's value and Jacobian entries, and `energy` each routed
    enthalpy row's increment to its declared value and the entries added to its declared row,
    by compiled row id; `members` each port's slots (indices in the point's signature, the
    assignment's order: ADR 0081 D5's membership)."""

    rendering: str | None
    near_threshold: bool = False
    dormant: bool = False
    reason: str | None = None
    rows: Mapping[str, tuple[float, tuple[tuple[str, float], ...]]] = MappingProxyType({})
    energy: Mapping[str, tuple[float, tuple[tuple[str, float], ...]]] = MappingProxyType({})
    members: Mapping[str, tuple[int, ...]] = MappingProxyType({})


class _OpenedRows(NamedTuple):
    """Check (1)'s residual rows at `x` and the verifier's opened system built with them: its
    values and row nominals in row order, the routed rows' and routed enthalpy rows' Jacobian
    entries by row index, and whether a label row has no tolerance (`label_row_unscaled`)."""

    rows: list[CheckResult]
    opened: list[float]
    nominal: list[float]
    routed: dict[int, tuple[tuple[str, float], ...]]
    energy: dict[int, tuple[tuple[str, float], ...]]
    unscaled: bool


@dataclass(frozen=True, slots=True)
class _Sourcing:
    """ADR 0081 D5: what `_Verifier.sourced` reads besides the source point: the flowing
    connection's slots, its producer, check (5)'s rows and the fresh provider."""

    stream: StreamSlots
    producer: UnitTerms
    phase: Sequence[CheckResult]
    provider: Any


def _opened(
    matrix: sp.csc_matrix,
    swaps: Mapping[int, _Swap],
    columns: Sequence[str],
    routed: Sequence[tuple[int, str, float]] = (),
    replaced: frozenset[int] = frozenset(),
) -> sp.csc_matrix:
    """R6: `matrix` (the declared Jacobian) with each swapped row replaced in place by its label
    row's entries, each routed row's (in `replaced`) by R3's, and the routed enthalpy rows'
    entries added (`routed`: the routed rows', then the enthalpy rows', in row order, as the
    run appends them)."""
    coo = matrix.tocoo()
    kept = np.array([row not in swaps and row not in replaced for row in coo.row], dtype=bool)
    column = {v: i for i, v in enumerate(columns)}
    labels = _label_entries(swaps) + list(routed)
    rows = np.concatenate([coo.row[kept], [r for r, _, _ in labels]]).astype(np.int64)
    cols = np.concatenate([coo.col[kept], [column[v] for _, v, _ in labels]]).astype(np.int64)
    data = np.concatenate([coo.data[kept], [d for _, _, d in labels]])
    return sp.csc_matrix((data, (rows, cols)), shape=matrix.shape)


def _swapped_check(label: zero_flow.LabelRow, declared: CheckResult) -> CheckResult:
    """R4: a selected form's swapped row's check (`declared` is its check as declared)."""
    if not label.tested:
        return dormant(id=declared.id, category="residual", subject=declared.subject)
    if declared.result == "fail":
        return replace(declared, reason=f"zero_flow_conflict({label.swapped})")
    return declared


def _replaced_checks(label: _Swap, declared: CheckResult) -> list[CheckResult]:
    """The replaced row's own checks: a form's `_swapped_check`; none for a controller's, whose
    claim replaces the declared row outright (DECISION F6-WO7b-11)."""
    return [] if isinstance(label, RegimeRow) else [_swapped_check(label, declared)]


def _entries(jac: Any, matrix: sp.csc_matrix) -> Jacobian:
    """The entries of `matrix` by `jac`'s row and column ids."""
    rows = {row: at for at, row in enumerate(jac.row_ids)}
    cols = {col: at for at, col in enumerate(jac.col_ids)}

    def entry(row: str, col: str) -> float | None:
        if row not in rows or col not in cols:
            return None
        return float(matrix[rows[row], cols[col]])

    return entry


class _Verifier:
    def __init__(self, evidence: V2Evidence) -> None:
        self.e = evidence
        self.at = dict(zip(evidence.variable_ids, evidence.x, strict=True))
        self.streams = {s.connection: s for s in evidence.streams}
        #: The verifier's own opened labels per point (check 5), read by check 7.
        self.labels: dict[str, tuple[str, ...]] = {}
        #: Check (2)'s count of floats compared bitwise; check (6)'s derived states; the fresh
        #: residual's state hash (the certificate's `target_state_sha256`).
        self.recomposed_floats = 0
        self.stream_points: tuple[StreamPoint, ...] = ()
        self.state_sha256 = ""
        #: Per composition key, whether its method is on the saturated-β route
        #: (`_saturated_pair`), read lazily.
        self.saturated_beta: dict[str, bool] = {}
        #: R2's selection per (instance, form); the opened system at `x` (CF-7).
        self.selection: dict[tuple[str, str], str | None] = {}
        #: R3/R10's routing per routed instance, in the fresh compile's order.
        self.routing: dict[str, _Route] = {}
        self.opened: tuple[tuple[float, ...], sp.csc_matrix] | None = None
        #: The verifier's own derived values, built on first use (PERF-3, I2): the energy
        #: bookkeeping per unit, the unit -> its energy, the amounts -> molar masses.
        self._energy_units: list[UnitEnergy] | None = None
        self._energy_by_unit: dict[str, UnitEnergy] | None = None
        self._molar_masses: dict[tuple[str, ...], tuple[float, ...]] | None = None
        #: ADR 0081 D1: each non-dormant point's claim (`capture`), or its capture's refusal;
        #: each point without a bound claim, the reason its check (5) rows carry.
        self.claims: Mapping[str, ClaimedState | str] = {}
        self.unbound: dict[str, str] = {}
        #: ADR 0081 D5: check (2)'s fresh evaluation and result per point, each routed port's
        #: (instance, point, port) by its amount variables, and each flowing connection's source.
        self.evaluations: dict[str, PointEvaluation] = {}
        self.state_results: dict[str, str] = {}
        self.ports: dict[tuple[str, ...], tuple[str, str, str]] = {}
        self.stream_sources: tuple[tuple[str, str], ...] = ()
        #: ADR 0081 D6 (the audit reads them): check (5)'s claimed state per judged point and
        #: each sourced connection's source.
        self.phase_points: dict[str, PhasePoint] = {}
        self.sources: dict[str, StreamSource] = {}
        #: The limitations `row_tolerance_raised` (`v2_row_tolerance`).
        self.raised: list[Limitation] = []
        #: Each derived specification's x[X] - r/J, by id (`own_specifications`).
        self.corrected: dict[str, float] = {}

    @functools.cached_property
    def assigned(self) -> MethodAssignment:
        return MethodAssignment.read(
            self.e.property_methods, self.e.connections, self.e.specifications
        )

    def inputs(self, point: str) -> tuple[float, ...]:
        values = tuple(self.at[v] for v in self.e.points[point][1])
        unit = next((u for u in self.e.units if u.instance == point.partition("#")[0]), None)
        if unit is None or unit.path is None:
            return values
        return node_inputs(unit.rates, self.streams[unit.inlets[0]].components, values)

    # -- ADR 0081 D1, D1.1: the claim --

    def capture(self) -> dict[str, ClaimedState | str]:
        """D1: each non-dormant point's claimed state, by value, from the solver model's
        evaluation at `x` (its T, slots' models, roots and amounts) and signature; P is x's.
        A capture that raises is the refusal's message (`claim_absent`)."""
        claims: dict[str, ClaimedState | str] = {}
        solver = self.e.solver_model
        for point, (spec, _) in self.e.points.items():
            values = self.inputs(point)
            count = len(values) - 2
            if _dormant(values[:count]):
                continue
            try:
                found = solver.evaluate(point, values)
                signature = solver.signature(point)
            except (DomainError, StatePointRefusedError) as error:
                claims[point] = str(error)
                continue
            if signature is None:
                claims[point] = f"{point}: not opened"
                continue
            roots: Sequence[int | None] = found.roots or (None,) * len(found.phase_amounts)
            slots = tuple(
                ClaimedSlot(model, root, tuple(n))
                for model, root, n in zip(
                    found.phase_models, roots, found.phase_amounts, strict=True
                )
            )
            rendered, slots = self._claimed_slots(point, spec, tuple(signature), slots)
            claims[point] = ClaimedState(
                rendered,
                found.temperature,
                values[count + [name for name, _ in spec].index("P")],
                slots,
            )
        return claims

    def _claimed_slots(
        self,
        point: str,
        spec: Sequence[tuple[str, str]],
        rendered: tuple[str, ...],
        slots: tuple[Any, ...],
    ) -> tuple[tuple[str, ...], tuple[Any, ...]]:
        """The capture's signature and slots (F6GAP rulings §2.4 item 1, A4 §12.4): on the
        saturated-β route a βP edge's empty slot (amount +0.0) is never written into a claim (the
        opening re-creates it); on any other route a zero slot stays and reaches D1.1 cause 4."""
        kept = [k for k, slot in enumerate(slots) if _total(slot.n) != 0.0]
        if len(kept) == len(slots) or "beta" not in (name for name, _ in spec):
            return rendered, slots
        key = self.e.solver_model.point_composition(point).key
        if key not in self.saturated_beta:  # read once per composition, only at such a slot
            provider = self.e.fresh_material()[0].composition(key).provider
            components = provider.describe().components
            face = getattr(provider, "face", None)
            self.saturated_beta[key] = _saturated_pair(provider, face, components)
        if not self.saturated_beta[key]:
            return rendered, slots
        return tuple(rendered[k] for k in kept), tuple(slots[k] for k in kept)

    def bind(
        self, point: str, claim: ClaimedState, model: MaterialModel, provider: Any
    ) -> str | None:
        """D1.1 causes 1 to 6, in order, from `x` and the fresh composition only: the first
        that fails, or `None` (cause 7, `label`, is `open_claimed`'s)."""
        spec = self.e.points[point][0]
        values = self.inputs(point)
        count = len(values) - 2
        names = [name for name, _ in spec]
        floats = [claim.temperature, claim.pressure, *(a for s in claim.slots for a in s.n)]
        if not all(math.isfinite(value) for value in floats):
            return "nonfinite"
        if _bits(claim.pressure) != _bits(values[count + names.index("P")]):
            return "P"
        cause = self._bound_temperature(claim, values, names, provider)
        if cause is not None:
            return cause
        cause = self._bound_support(claim, values, self.reactor_law(point, model))
        if cause is not None:
            return cause
        face = model.phase_face(point)
        description = provider.describe_method()
        models = (
            face.phase_models
            if face is not None
            else tuple(m.phase for m in description.phase_models)
        )
        if not claim.slots or any(slot.model not in models for slot in claim.slots):
            return "model"
        if description.fluid_model == "single":
            return self._bound_roots(claim, face)
        return None

    def _bound_temperature(
        self, claim: ClaimedState, values: tuple[float, ...], names: list[str], provider: Any
    ) -> str | None:
        """D1.1 cause 3: the claim's T is x's bitwise when T is an input, else inside the
        provider's T domain; `T` when not, else `None`."""
        count = len(values) - 2
        if "T" in names:
            if _bits(claim.temperature) != _bits(values[count + names.index("T")]):
                return "T"
        else:
            box = provider.describe().domain.get("T")
            if box is not None and not box[0] <= claim.temperature <= box[1]:
                return "T"
        return None

    def reactor_law(self, point: str, model: MaterialModel) -> ConservedLaw | None:
        """What the point conserves, from the records of the point's own composition on `model` and
        the revision's reactions; `None` for a point without a `basis` (ADR 0082 D1)."""
        unit, _, local = point.partition("#")
        conserved = next((u.conserved for u in self.e.units if u.instance == unit), None)
        if conserved is None or local not in conserved.points:
            return None
        records = model.components(self.e.solver_model.point_composition(point).key)
        return conserved_law(conserved.points[local], records, conserved.reactions)

    def _bound_support(
        self, claim: ClaimedState, values: tuple[float, ...], law: ConservedLaw | None
    ) -> str | None:
        """D1.1 cause 4: every slot has x's component count, no amount off x's support (at a point
        that conserves `law`: off what it can form from the inlets) and a positive total;
        `support` when not, else `None`."""
        count = len(values) - 2
        support = [amount > 0.0 for amount in values[:count]]
        if law is not None:
            feeds = inlets_of(law, values[:count])
            fed = frozenset(i for feed in feeds for i, a in enumerate(feed) if a > 0.0)
            count = len(law.components)
            reachable = formable(law, fed)
            support = [i in reachable for i in range(count)]
        for slot in claim.slots:
            if len(slot.n) != count or any(
                a != 0.0 for a, held in zip(slot.n, support, strict=True) if not held
            ):
                return "support"
            if not _total(slot.n) > 0.0:
                return "support"
        return None

    def _bound_roots(self, claim: ClaimedState, face: PhaseModelEvaluator | None) -> str | None:
        """D1.1 cause 6 for a `single` method: each slot's held root read on its density
        branch of the fresh face; `root` when not, else `None`."""
        for slot in claim.slots:
            if face is None or slot.root is None:
                return "root"
            x = _fractions(slot.n)
            fresh = face.evaluate(
                slot.model,
                np.array([claim.temperature]),
                np.array([claim.pressure]),
                np.array([x], dtype=float),
            )
            # the held root read on its density branch (W3 rulings §12 rule 2, §16.4)
            if held_root(fresh, slot.root) is None:
                return "root"
        return None

    def solver_values(self, point: str, values: tuple[float, ...]) -> tuple[float, ...] | str:
        """A dormant point's values on the solver model at `values`, or the refusal's text when
        the solver model cannot evaluate it (never opened: a start that stopped, DECISION
        W3-RV3-1), which `compiled_checks` records as `capture` records a flowing one's."""
        try:
            return self.e.solver_model.evaluate(point, values).values
        except (DomainError, StatePointRefusedError) as error:
            return str(error)

    def recompose(self, point: str, model: MaterialModel, claim: ClaimedState) -> tuple[int, int]:
        """D3: at each claimed phase (T, P, x_j, model) every output of the fresh face against
        the solver face's at the identical inputs, bitwise; (differing floats, floats
        compared). A refusal on one side only differs by one; on both, by its message."""
        differing = compared = 0
        for slot in claim.slots:
            x = _fractions(slot.n)
            fresh = model.phase_outputs(point, slot.model, claim.temperature, claim.pressure, x)
            solver = self.e.solver_model.phase_outputs(
                point, slot.model, claim.temperature, claim.pressure, x
            )
            if isinstance(fresh, str) or isinstance(solver, str):
                differing += int(fresh != solver)
                continue
            mine = [(name, v) for name, found in fresh for v in found]
            theirs = [(name, v) for name, found in solver for v in found]
            compared += len(mine)
            differing += abs(len(mine) - len(theirs)) + sum(
                a[0] != b[0] or _bits(a[1]) != _bits(b[1])
                for a, b in zip(mine, theirs, strict=False)
            )
        return differing, compared

    def mass_flow(self, stream: StreamSlots) -> float:
        total = 0.0
        for mass, amount in zip(stream.molar_masses, stream.amounts, strict=True):
            total += mass * self.at[amount]
        return total

    # -- (1), (2), (8): the fresh compile --

    def compiled_checks(self) -> tuple[list[CheckResult], list[CheckResult], RegularityEvidence]:
        built = self.e.fresh_material()
        model = built[0]
        fresh = self.e.fresh_compile(built)
        self.raised = raised_tolerances(fresh.compiled, self.e.row_tolerance, self.e.kind_tolerance)
        points, refused, evaluations, floats = self._point_rows(model, fresh)
        self.recomposed_floats = floats
        self.evaluations = evaluations
        self.state_results = {c.subject: c.result for c in points}
        self.ports = {
            tuple(vid for _, vid in rows): (name, found.point, port)
            for name, found in fresh.compiled.routed.items()
            for port, rows in found.ports
        }
        self.selection = self.select(fresh, model, refused)
        self.routing = {
            name: self.route(fresh, model, name, evaluations) for name in fresh.compiled.routed
        }
        controllers = Controllers(
            self.e.units,
            self.e.signals,
            self.e.claimed,
            self.at,
            {**self.e.row_tolerance, **self.e.label_tolerance},
        )
        points.extend([*self.form_checks(fresh), *controllers.checks()])
        x = np.array(self.e.x, dtype=np.float64)
        meta = fresh.backend.metadata
        context = EvaluationContext(meta.model_version, meta.constants_sha256)
        residual, status = _asked(lambda: fresh.backend.residual(x, context))
        # every answer has it, a refused one too; where a unit's external model has failed there is
        # no answer, and the certificate names its state all the same
        self.state_sha256 = (
            state_sha256(x, fresh.backend.metadata.variable_ids)
            if residual is None
            else residual.state_sha256
        )
        if status != "ok" or residual.values is None:
            reason = f"fresh residual: {status}"
            return (
                [
                    unsupported(
                        id="residual.all", category="residual", subject="flowsheet", reason=reason
                    )
                ],
                points,
                _unscreened("fresh_residual_unavailable"),
            )
        swaps = self._swaps(fresh, residual.equation_ids, controllers)
        # R3, R10: the routed rows (replaced in place) and the routed enthalpy rows (added to)
        routes = {
            row: (name, part)
            for name, found in self.routing.items()
            for part in (found.rows, found.energy)
            for row in part
        }
        opened = self._opened_rows(residual, swaps, routes)
        jac, status = _asked(lambda: fresh.backend.jacobian(x, context))
        if status == "ok":
            regularity = self._regularity(fresh, residual, jac, swaps, opened)
        else:
            # the rows on what the revision declares read the Jacobian; a refused one holds zeros
            reason = f"fresh jacobian: {status}"
            opened.rows.append(
                unsupported(
                    id="declared.all", category="residual", subject="flowsheet", reason=reason
                )
            )
            regularity = _unscreened("fresh_jacobian_unavailable")
        # after `_regularity`, which adds the declared rows to `opened.rows`
        rows = compared_tolerances(
            opened.rows, fresh.compiled, self.e.row_tolerance, self.e.kind_tolerance
        )
        return rows, points, regularity

    def _swaps(
        self, fresh: FreshCompile, rows: Sequence[str], controllers: Controllers
    ) -> dict[int, _Swap]:
        """R1, R4, R5: each selected form's swapped rows by index, replaced by their label rows;
        then each saturated controller's declared row, by its claimed regime's."""
        index = {row: at for at, row in enumerate(rows)}
        swaps: dict[int, _Swap] = {
            index[label.swapped]: label
            for key, labels in fresh.compiled.labels.items()
            if self.selection.get(key) == zero_flow.PRESENT
            for label in labels
        }
        swaps.update((index[row], found) for row, found in controllers.rows().items())
        return swaps

    def _point_rows(
        self, model: MaterialModel, fresh: FreshCompile
    ) -> tuple[list[CheckResult], set[str], dict[str, PointEvaluation], int]:
        """Check (2) at each fresh point in the compile's order: the rows, the refused points,
        the fresh evaluations and the count of floats compared bitwise."""
        points: list[CheckResult] = []
        refused: set[str] = set()
        #: Check (2)'s fresh evaluation per point (R3 reads it; never evaluated twice).
        evaluations: dict[str, PointEvaluation] = {}
        floats = 0
        for point in fresh.compiled.points:
            compared = self._point_row(point, model, evaluations, points)
            composed = [m.point_composition(point).method for m in (model, self.e.solver_model)]
            points[-1] = _under(points[-1], composed, self.assigned.of_point(point))
            if compared is None:
                refused.add(point)
            else:
                floats += compared
        return points, refused, evaluations, floats

    def _point_row(
        self,
        point: str,
        model: MaterialModel,
        evaluations: dict[str, PointEvaluation],
        points: list[CheckResult],
    ) -> int | None:
        """Check (2) at `point`: its row appended to `points`; the floats it compared (none
        counted when the signatures differ), or `None` when the point is refused."""
        values = self.inputs(point)
        subject = f"state_point.{point}"
        claim = self.claims.get(point)
        if isinstance(claim, str):
            points.append(_failed(subject, "residual", point, f"claim_absent({claim})"))
            self.unbound[point] = "claim_absent"
            return None
        provider = model.point_composition(point).provider  # the point's own (F4-BND §4.7)
        cause = None if claim is None else self.bind(point, claim, model, provider)
        faceless = False
        try:
            if claim is None:
                # a dormant point (ADR 0065 D6): no claim, no flash (DECISION F6-W4b3a-2)
                model.open(point, values)
            elif cause is None:
                faceless = model.open_claimed(point, values, claim) is None
            if cause is None:
                evaluations[point] = model.evaluate(point, values)
        except ClaimNotRenderedError:
            cause = "label"
        except (DomainError, StatePointRefusedError) as error:
            points.append(_failed(subject, "residual", point, f"fresh evaluation refused: {error}"))
            return None
        if cause is not None:
            points.append(_failed(subject, "residual", point, f"claim_unbound({cause})"))
            self.unbound[point] = "claim_unbound"
            return None
        if claim is not None:
            differing, compared = self.recompose(point, model, claim)
            if faceless:
                differing += _off_claim(claim, evaluations[point])
        else:
            found = evaluations[point].values
            solver = self.solver_values(point, values)
            if isinstance(solver, str):
                points.append(_failed(subject, "residual", point, f"claim_absent({solver})"))
                self.unbound[point] = "claim_absent"
                return None
            if model.signature(point) != self.e.solver_model.signature(point):
                reason = (
                    f"signature {model.signature(point)} != {self.e.solver_model.signature(point)}"
                )
                points.append(_failed(subject, "residual", point, reason))
                return 0
            differing = sum(_bits(a) != _bits(b) for a, b in zip(found, solver, strict=True)) + abs(
                len(found) - len(solver)
            )
            compared = len(found)
        points.append(
            evaluated(
                id=subject,
                category="residual",
                subject=point,
                value=float(differing),
                tolerance=0.0,
            )
        )
        return compared

    def _opened_rows(
        self,
        residual: Any,
        swaps: Mapping[int, _Swap],
        routes: Mapping[str, tuple[str, Mapping[str, Any]]],
    ) -> _OpenedRows:
        """Check (1)'s residual rows at `x` in the compile's order, each routed row replaced
        (R3, R10), each routed enthalpy row added to, each swapped row followed by its label row
        (R1, R4, R5); with the opened system's values and row nominals."""
        rows: list[CheckResult] = []
        opened: list[float] = []
        nominal: list[float] = []
        routed: dict[int, tuple[tuple[str, float], ...]] = {}
        energy: dict[int, tuple[tuple[str, float], ...]] = {}
        unscaled = False
        for at, (row, value) in enumerate(zip(residual.equation_ids, residual.values, strict=True)):
            if at not in swaps and row in routes:
                name, part = routes[row]
                undetermined = self.routing[name].reason
                if undetermined is not None:
                    rows.append(_failed(f"residual.{row}", "residual", row, undetermined))
                    opened.append(math.nan)
                    nominal.append(self.e.row_nominal[row])
                    continue
                change, entries = part[row]
                if part is self.routing[name].rows:
                    value, routed[at] = change, entries
                else:
                    value, energy[at] = float(value) + change, entries
            check = evaluated(
                id=f"residual.{row}",
                category="residual",
                subject=row,
                value=float(value),
                tolerance=self.e.row_tolerance[row],
                reference=self.e.row_nominal[row],
            )
            label = swaps.get(at)
            if label is None:
                rows.append(check)
                opened.append(float(value))
                nominal.append(self.e.row_nominal[row])
                continue
            rows.extend(_replaced_checks(label, check))
            labelled = label.value(self.at)
            tolerance = self.e.label_tolerance.get(label.row)
            reference = self.e.label_nominal.get(label.row)
            opened.append(labelled)
            if tolerance is None or reference is None:
                rows.append(
                    unsupported(
                        id=f"residual.{label.row}",
                        category="residual",
                        subject=label.row,
                        reason=f"label_tolerance_missing({label.kind})",
                    )
                )
                unscaled = True
                nominal.append(1.0)
                continue
            rows.append(
                evaluated(
                    id=f"residual.{label.row}",
                    category="residual",
                    subject=label.row,
                    value=labelled,
                    tolerance=tolerance,
                    reference=reference,
                )
            )
            nominal.append(reference)
        return _OpenedRows(rows, opened, nominal, routed, energy, unscaled)

    def _regularity(
        self,
        fresh: FreshCompile,
        residual: Any,
        jac: Any,
        swaps: Mapping[int, _Swap],
        opened_rows: _OpenedRows,
    ) -> RegularityEvidence:
        """Check (1)'s declared rows appended to `opened_rows.rows`; the verifier's opened
        system at `x` kept; check (8)'s screen of it, scaled, or why it is not screened."""
        rows, opened, nominal, routed, energy, unscaled = opened_rows
        shape = (len(jac.row_ids), len(jac.col_ids))
        matrix = sp.csc_matrix((jac.data, jac.indices, jac.indptr), shape=shape)
        rows.extend(self.declared_rows(fresh, residual, _entries(jac, matrix), swaps))
        matrix = self._opened_matrix(matrix, swaps, jac.col_ids, routed, energy)
        #: The verifier's opened system at `x` (CF-7, CR-7): residual values and Jacobian.
        self.opened = (tuple(opened), matrix)
        if None in self.selection.values():
            return _unscreened("selection_undetermined")
        if any(found.reason is not None for found in self.routing.values()):
            return _unscreened("routing_undetermined")
        if unscaled:
            return _unscreened("label_row_unscaled")
        if swaps or routed or energy:
            rscale = sp.diags([1.0 / n for n in nominal])
            scaled_residual = np.array([v / n for v, n in zip(opened, nominal, strict=True)])
        else:
            rscale = sp.diags([1.0 / self.e.row_nominal[r] for r in jac.row_ids])
            scaled_residual = np.array(
                [
                    v / self.e.row_nominal[r]
                    for r, v in zip(residual.equation_ids, residual.values, strict=True)
                ]
            )
        cscale = sp.diags([self.e.column_nominal[c] for c in jac.col_ids])
        scaled = sp.csc_matrix(rscale @ matrix @ cscale)
        return screen(
            scaled,
            scales_provenance="SolvePolicy.scales kind nominals",
            scaled_residual=scaled_residual,
        )

    def _opened_matrix(
        self,
        matrix: sp.csc_matrix,
        swaps: Mapping[int, _Swap],
        columns: Sequence[str],
        routed: Mapping[int, tuple[tuple[str, float], ...]],
        energy: Mapping[int, tuple[tuple[str, float], ...]],
    ) -> sp.csc_matrix:
        """The fresh Jacobian at `x` opened as the run's: swapped rows replaced by their label
        rows, routed rows replaced and routed enthalpy rows added to; unchanged when none."""
        if routed or energy:
            added = [
                (at, v, d)
                for found in (routed, energy)
                for at, entries in sorted(found.items())
                for v, d in entries
            ]
            matrix = _opened(matrix, swaps, columns, added, frozenset(routed))
        elif swaps:
            matrix = _opened(matrix, swaps, columns)
        return matrix

    def declared_rows(
        self, fresh: FreshCompile, residual: Any, entry: Jacobian, swaps: Mapping[int, _Swap]
    ) -> list[CheckResult]:
        """Check (1)'s rows on what the revision declares: its specifications, then its probes."""
        values = {
            row: float(v) for row, v in zip(residual.equation_ids, residual.values, strict=True)
        }
        found = self.specification_rows(fresh, values, entry, swaps)
        found += self.signal_rows(values, entry)
        pinned = pins(self.e.signals, self.at)
        if pinned:
            found += sink_checks(
                self.e.signals, values, self.pinned_residual(pinned), self.e.row_tolerance
            )
        return found

    def pinned_residual(self, pinned: Mapping[str, Pin]) -> dict[str, float] | None:
        """The declared rows' residuals at `x` of the compile with `pinned` held constant
        (`verify/v2_sink.py`), its points opened as check (2)'s; `None` when there is none."""
        if self.e.pinned_compile is None:
            return None
        built = self.e.fresh_material()
        fresh = self.e.pinned_compile(built, pinned)
        self._point_rows(built[0], fresh)
        meta = fresh.backend.metadata
        context = EvaluationContext(meta.model_version, meta.constants_sha256)
        x = np.array(self.e.x, dtype=np.float64)
        found, status = _asked(lambda: fresh.backend.residual(x, context))
        if status != "ok" or found.values is None:
            return None
        return {row: float(v) for row, v in zip(found.equation_ids, found.values, strict=True)}

    def specification_rows(
        self,
        fresh: FreshCompile,
        residual: Mapping[str, float],
        entry: Jacobian,
        swaps: Mapping[int, _Swap],
    ) -> list[CheckResult]:
        """Check (1)'s `specification.<S>` rows (`verify/specification_check.py`): the declared
        specifications at their declared tolerances, on the fresh compile's residual and (unopened)
        Jacobian at `x`, the verifier's own swaps and the fresh points dormant in `x`."""
        asleep = frozenset(
            point
            for point, bound in fresh.compiled.points.items()
            if _dormant([self.at[v] for v in bound.amounts])
        )
        for declaration in self.e.specifications:
            value = corrected_value(declaration, self.at, residual, entry)
            if value is not None:
                self.corrected[str(declaration["id"])] = value
        return specification_checks(
            self.e.specifications,
            self.at,
            compiled=tuple(residual),
            swapped=frozenset(label.swapped for label in swaps.values()),
            asleep=asleep,
            residual=residual,
            jacobian=entry,
            sinks={
                c["to"]["specification"]: signal_variable_id(c["id"])
                for c in self.e.signals
                if "specification" in c["to"]
            },
        )

    def own_specifications(self, rows: Sequence[CheckResult]) -> list[CheckResult]:
        """`rows` with each derived specification held to the verifier's own X of the stream the
        revision names (F6 review M1); run after `point_checks`, whose stream states it reads."""
        temperatures = {p.connection: p.temperature for p in self.stream_points}

        def own(derived: str, stream: str) -> float | None:
            if stream not in self.streams:
                return None
            if derived == "T" and stream in temperatures:
                return temperatures[stream]
            try:
                found = rediscovered(self.e.fresh_material()[0], self._derived_input(stream))
            except (DomainError, StatePointRefusedError):
                return None
            return found[0] if derived == "T" else found[1]

        return own_value_checks(rows, self.e.specifications, self.corrected, own)

    def _derived_input(self, stream: str) -> StreamPointInput:
        """What a derived X of the connection `stream` is of: the connection, or for a routed
        outlet its (ĥ, P) point's inputs (sheet C3)."""
        slots = self.streams[stream]
        port = self.ports.get(tuple(slots.amounts))
        if port is None:
            return self.stream_input(slots)
        *n, h, pressure = self.inputs(port[1])
        return StreamPointInput(stream, tuple(n), h, pressure, slots.substream)

    def signal_rows(self, residual: Mapping[str, float], entry: Jacobian) -> list[CheckResult]:
        """Check (1)'s `signal.<c>` rows (`verify/v2_signal.py`): each probe as the revision
        writes it, read by the verifier at `x`."""
        return signal_checks(
            self.e.signals,
            Solved(
                self.at,
                {s.connection: self.stream_input(s) for s in self.e.streams},
                self.e.energies,
                self.e.row_tolerance,
                residual,
                entry,
                lambda: self.e.fresh_material()[0],
            ),
        )

    def stream_input(self, stream: StreamSlots) -> StreamPointInput:
        """The connection `stream` as `x` gives it."""
        return StreamPointInput(
            stream.connection,
            tuple(self.at[a] for a in stream.amounts),
            self.at[stream.h],
            self.at[stream.pressure],
            stream.substream,
        )

    # -- R2, R7: the zero-flow forms --

    def select(
        self, fresh: FreshCompile, model: MaterialModel, refused: set[str]
    ) -> dict[tuple[str, str], str | None]:
        """R2: each declared form's selection at `x` (`present`, `absent`, or `None` when its
        point's fresh opening was refused), in the declaration's order."""
        ports = {
            d.instance: {
                port: tuple(
                    v for c in connections if c in self.streams for v in self.streams[c].amounts
                )
                for port, connections, _ in d.ports
            }
            for d in fresh.compiled.declarations
        }
        found: dict[tuple[str, str], str | None] = {}
        for key in fresh.compiled.forms:
            trigger = fresh.triggers[key]
            found[key] = self._selected(key, trigger, ports, model, refused)
        return found

    def _selected(
        self,
        key: tuple[str, str],
        trigger: Any,
        ports: Mapping[str, Mapping[str, tuple[str, ...]]],
        model: MaterialModel,
        refused: set[str],
    ) -> str | None:
        """R2 for the form `key` with its trigger (D7): `present`, `absent`, or `None` when its
        point's fresh opening was refused."""
        if trigger[0] == "port":
            present = _dormant([self.at[v] for v in ports[key[0]][trigger[1]]])
        elif trigger[0] == "ports":
            found = [_dormant([self.at[v] for v in ports[key[0]][port]]) for port in trigger[1:]]
            present = all(found)
        elif trigger[0] == "phase_inactive":
            point = f"{key[0]}#{trigger[1]}"
            if point in refused:
                return None
            signature = model.signature(point)
            present = signature is not None and trigger[2] not in signature
        else:
            raise ValueError(f"form {key}: trigger {trigger!r} is not one of D7's")
        return zero_flow.PRESENT if present else zero_flow.ABSENT

    # -- R3, R10: the routed points --

    def route(
        self,
        fresh: FreshCompile,
        model: MaterialModel,
        name: str,
        evaluations: Mapping[str, PointEvaluation],
    ) -> _Route:
        """R3 (R10 when the point's amounts in `x` are `_dormant`): the routing of instance
        `name`'s point on the fresh model at `x`, its routed rows and routed enthalpy rows from
        check (2)'s evaluation (module docstring)."""
        routed = fresh.compiled.routed[name]
        bound = fresh.compiled.points[routed.point]
        inputs = (*bound.amounts, *bound.spec_inputs)
        enthalpy = fresh.routed_enthalpy.get(name, {})
        rows = [
            (port, k, row, vid)
            for port, found in routed.ports
            for k, (row, vid) in enumerate(found)
        ]
        if _dormant([self.at[v] for v in bound.amounts]):
            return _Route(
                None,
                dormant=True,
                rows={row: (self.at[vid] - 0.0, ((vid, 1.0),)) for _, _, row, vid in rows},
                energy={row: (-0.0, ()) for row in enthalpy.values()},
            )
        reason, answer, slots = self._route_assignment(model, routed, inputs, evaluations)
        if reason is not None:
            undetermined = {row: (math.nan, ()) for _, _, row, _ in rows}
            return _Route(
                None,
                reason=reason,
                rows=undetermined,
                energy={row: (math.nan, ()) for row in enthalpy.values()},
            )
        assignment = answer.assignment
        evaluation = evaluations[routed.point]
        values = self._route_values(rows, assignment, slots, evaluation, inputs)
        energy = self._route_energy(enthalpy, assignment, slots, evaluation, inputs)
        members = {port: tuple(slots[p] for p in assignment.port(port)) for port, _ in routed.ports}
        return _Route(
            assignment.render(),
            bool(answer.near_threshold),
            rows=values,
            energy=energy,
            members=members,
        )

    def _route_assignment(
        self,
        model: MaterialModel,
        routed: Any,
        inputs: tuple[str, ...],
        evaluations: Mapping[str, PointEvaluation],
    ) -> tuple[str | None, Any, dict[str, int]]:
        """R3's assignment of `routed`'s point on the fresh model at `x`: the reason it is
        undetermined (or `None`), the router's answer and the point's slot per phase rendering."""
        reason = None
        answer: Any = None
        slots: dict[str, int] = {}
        try:
            if routed.point in self.unbound:
                # ADR 0081 D1, D1.1: no bound claim, nothing to route (no rediscovery)
                raise DomainError(f"{routed.point}: {self.unbound[routed.point]}")
            # ADR 0081 D2: at the claim's opening the claim's answer, no flash
            result = model.discover(routed.point, tuple(self.at[v] for v in inputs))
        except (DomainError, StatePointRefusedError) as error:
            reason = f"fresh routing refused: {error}"
        else:
            phases = [
                Phase(p.phase.render(), p.phase.family, p.character, p.q, 1.0 / p.v)
                for p in result.phases
            ]
            answer = route(routed.routing, phases)
            assignment = answer.assignment
            signature = model.signature(routed.point) or ()
            slots = {rendering: slot for slot, rendering in enumerate(signature)}
            missing = [
                p for port, _ in routed.ports for p in assignment.port(port) if p not in slots
            ]
            if missing:
                reason = f"routing_phase_not_open({missing[0]})"
            elif routed.point not in evaluations:
                reason = f"fresh routing refused: state_point.{routed.point} not evaluated"
        return reason, answer, slots

    def _route_values(
        self,
        rows: Sequence[tuple[str, int, str, str]],
        assignment: Any,
        slots: Mapping[str, int],
        evaluation: PointEvaluation,
        inputs: tuple[str, ...],
    ) -> dict[str, tuple[float, tuple[tuple[str, float], ...]]]:
        """R3's routed rows: each port amount's value at `x` less the sum of its phases' amounts
        (from +0.0, assignment order) and its Jacobian entries."""
        values: dict[str, tuple[float, tuple[tuple[str, float], ...]]] = {}
        for port, k, row, vid in rows:
            total = 0.0
            entries = [(vid, 1.0)]
            for phase in assignment.port(port):
                slot = slots[phase]
                total += evaluation.phase_amounts[slot][k]
                derivative = evaluation.phase_amount_rows[slot][k]
                entries.extend((v, -d) for v, d in zip(inputs, derivative, strict=True))
            values[row] = (self.at[vid] - total, tuple(entries))
        return values

    def _route_energy(
        self,
        enthalpy: Mapping[str, str],
        assignment: Any,
        slots: Mapping[str, int],
        evaluation: PointEvaluation,
        inputs: tuple[str, ...],
    ) -> dict[str, tuple[float, tuple[tuple[str, float], ...]]]:
        """R3's routed enthalpy rows: each port's increment to its declared row and the
        entries added to that row's Jacobian (below)."""
        # DECISION F6-W5b4b-1: FLS-h:<port> is declared ṁ_port ĥ_port; the verifier's own
        # assignment subtracts Σ n_p h_p of the port's phases (from +0.0, assignment order) and
        # adds -(h dn + n dh) to the row, n_p, h_p and their rows by slot from the point's
        # channels (LINE07-X08 round 2, ruling 1; `V2Problem._routed`'s form)
        energy: dict[str, tuple[float, tuple[tuple[str, float], ...]]] = {}
        for port, row in enthalpy.items():
            flow = 0.0
            added: list[tuple[str, float]] = []
            for phase in assignment.port(port):
                slot = slots[phase]
                amounts, amount_rows = (
                    evaluation.phase_amounts[slot],
                    evaluation.phase_amount_rows[slot],
                )
                n = 0.0
                for amount in amounts:
                    n += amount
                h = evaluation.phase_enthalpies[slot]
                d_n = [sum(r[j] for r in amount_rows) for j in range(len(inputs))]
                flow += n * h
                pairs = zip(d_n, evaluation.phase_enthalpy_rows[slot], strict=True)
                added.extend(
                    (v, -(h * dn + n * dh)) for v, (dn, dh) in zip(inputs, pairs, strict=True)
                )
            energy[row] = (-flow, tuple(added))
        return energy

    def form_checks(self, fresh: FreshCompile) -> list[CheckResult]:
        """R7: the run's claimed forms against the selection (O4: a mismatch fails; O5: no check
        when both sides are `absent`); then the run's claimed routing of each routed instance
        against R3's (R8: flagged near threshold when the verifier's routing is; R10: `dormant`
        at a dormant point; `unsupported(routing_undetermined)` when R3 cannot route, DECISION
        F6-W5b4b-2); then each claim the compile does not declare."""
        claimed = {
            subject: value
            for coordinate, subject, value in self.e.claimed
            if coordinate == zero_flow.COORDINATE
        }
        found: list[CheckResult] = []
        for (instance, form), state in self.selection.items():
            check = self._form_check(instance, form, state, claimed)
            if check is not None:
                found.append(check)
        routings = {
            subject: value
            for coordinate, subject, value in self.e.claimed
            if coordinate == _ROUTING
        }
        for instance, routing in self.routing.items():
            found.append(self._routing_check(instance, routing, routings))
        declared = {f"{instance}:{form}" for instance, form in self.selection}
        for coordinate, subject, _ in self.e.claimed:
            if coordinate == zero_flow.COORDINATE and subject not in declared:
                instance, _, form = subject.partition(":")
                check_id = f"phase_admissibility.{instance}.{zero_flow.COORDINATE}.{form}"
            elif coordinate == _ROUTING and subject not in self.routing:
                check_id = f"phase_admissibility.{subject}.{_ROUTING}"
            else:
                continue
            check = evaluated(
                id=check_id,
                category="phase_admissibility",
                subject=subject,
                value=1.0,
                tolerance=0.0,
            )
            found.append(replace(check, reason="undeclared_coordinate"))
        return found

    def _form_check(
        self, instance: str, form: str, state: str | None, claimed: Mapping[str, str]
    ) -> CheckResult | None:
        """R7 on the declared form `instance:form` with selection `state`: unsupported when
        undetermined, none when both sides are `absent` (O5), else evaluated (O4)."""
        subject = f"{instance}:{form}"
        check_id = f"phase_admissibility.{instance}.{zero_flow.COORDINATE}.{form}"
        run = claimed.get(subject)
        if state is None:
            return unsupported(
                id=check_id,
                category="phase_admissibility",
                subject=subject,
                reason="selection_undetermined",
            )
        if zero_flow.PRESENT not in (state, run):
            return None
        check = evaluated(
            id=check_id,
            category="phase_admissibility",
            subject=subject,
            value=0.0 if (run or zero_flow.ABSENT) == state else 1.0,
            tolerance=0.0,
        )
        if check.result == "fail":
            reason = f"selection_mismatch(run={run or 'unclaimed'}, state={state})"
            check = replace(check, reason=reason)
        return check

    def _routing_check(
        self, instance: str, routing: _Route, routings: Mapping[str, str]
    ) -> CheckResult:
        """R7 on the routed `instance`'s claimed routing against R3's `routing` (R8, R10,
        DECISION F6-W5b4b-2)."""
        check_id = f"phase_admissibility.{instance}.{_ROUTING}"
        if routing.dormant:
            return dormant(id=check_id, category="phase_admissibility", subject=instance)
        if routing.rendering is None:
            return unsupported(
                id=check_id,
                category="phase_admissibility",
                subject=instance,
                reason="routing_undetermined",
            )
        run = routings.get(instance)
        check = evaluated(
            id=check_id,
            category="phase_admissibility",
            subject=instance,
            value=0.0 if run == routing.rendering else 1.0,
            tolerance=0.0,
        )
        if check.result == "fail":
            reason = f"selection_mismatch(run={run or 'unclaimed'}, state={routing.rendering})"
            check = replace(check, reason=reason)
        return replace(check, near_threshold=routing.near_threshold)

    # -- (3), (4): balances from the slots --

    def material_checks(self) -> list[CheckResult]:
        found: list[CheckResult] = []
        for unit in self.e.units:
            if unit.balanced:
                found.extend(self._balances(unit))
        return found

    def _balances(self, unit: UnitTerms) -> list[CheckResult]:
        """Check (3) of one balanced unit, per component of its first inlet."""
        inlets = [self.streams[c] for c in unit.inlets]
        outlets = [self.streams[c] for c in unit.outlets]
        name = unit.instance
        if unit.conserved is not None and "elements" in unit.conserved.points.values():
            return self._element_balances(unit, inlets, outlets)
        if unit.external:
            return self._external_balances(unit, inlets, outlets)
        absent = next((xi for xi, _ in unit.reactions if xi not in self.at), None)
        if absent is not None:
            return [
                unsupported(
                    id=f"material_balance.{name}.{component}",
                    category="material_balance",
                    subject=name,
                    reason=f"no extent {absent}",
                )
                for component in inlets[0].components
            ]
        found = []
        for index, component in enumerate(inlets[0].components):
            terms = [self.at[s.amounts[index]] for s in outlets] + [
                -self.at[s.amounts[index]] for s in inlets
            ]
            # Amendment 9-5: −ν_c,r ξ_r after the slots (none for a unit without reactions)
            terms += [-nu[component] * self.at[xi] for xi, nu in unit.reactions if component in nu]
            found.append(
                evaluated(
                    id=f"material_balance.{name}.{component}",
                    category="material_balance",
                    subject=name,
                    value=math.fsum(terms),
                    tolerance=KIND_TOLERANCE["molar_flow"],
                )
            )
        return found

    def _external_balances(
        self, unit: UnitTerms, inlets: Sequence[StreamSlots], outlets: Sequence[StreamSlots]
    ) -> list[CheckResult]:
        """Check (3) of an external unit: Σ_out - Σ_in of each row it conserves, within the flow
        tolerance. No row of the unit states it (X27 design note, sections 5.1 and 9)."""
        return [
            evaluated(
                id=f"material_balance.{unit.instance}.{name}",
                category="material_balance",
                subject=unit.instance,
                value=math.fsum(
                    sign * row[c] * self.at[amount]
                    for sign, streams in ((1.0, outlets), (-1.0, inlets))
                    for s in streams
                    for c, amount in zip(s.components, s.amounts, strict=True)
                ),
                tolerance=KIND_TOLERANCE["molar_flow"],
            )
            for name, row in unit.external
        ]

    def _element_balances(
        self, unit: UnitTerms, inlets: Sequence[StreamSlots], outlets: Sequence[StreamSlots]
    ) -> list[CheckResult]:
        """Check (3) of a unit that conserves elements only: per element Σ_out - Σ_in of its
        amounts in the slots, within the flow tolerance (X13-spec section 4, V1)."""
        model = self.e.fresh_material()[0]
        point = f"{unit.instance}#{next(iter(unit.conserved.points))}"  # type: ignore[union-attr]
        law = self.reactor_law(point, model)
        assert law is not None
        return [
            evaluated(
                id=f"material_balance.{unit.instance}.{name}",
                category="material_balance",
                subject=unit.instance,
                value=math.fsum(
                    sign * float(a) * self.at[s.amounts[i]]
                    for sign, streams in ((1.0, outlets), (-1.0, inlets))
                    for s in streams
                    for i, a in enumerate(row)
                ),
                tolerance=KIND_TOLERANCE["molar_flow"],
            )
            for name, row in zip(law.names, law.rows, strict=True)
        ]

    def heats(self, unit: UnitTerms) -> tuple[float, ...]:
        """The heat into `unit` (ADR 0001 D4.1) per energy port, the unconnected ones first."""
        owned = tuple(self.at[v] for v in unit.duties)
        return owned + connected_inputs(self.e.energies, self.at, unit.instance, HEAT)

    def works(self, unit: UnitTerms) -> tuple[float, ...]:
        """The work into `unit`, as `heats`."""
        owned = tuple(self.at[v] for v in unit.works)
        return owned + connected_inputs(self.e.energies, self.at, unit.instance, WORK)

    def energy_units(self) -> list[UnitEnergy]:
        if self._energy_units is None:
            self._energy_units = self._build_energy_units()
        return self._energy_units

    def _build_energy_units(self) -> list[UnitEnergy]:
        def energy(connection: str) -> StreamEnergy:
            stream = self.streams[connection]
            mdot = self.mass_flow(stream)
            return StreamEnergy(connection, mdot, mdot * self.at[stream.h])

        return [
            UnitEnergy(
                u.instance,
                tuple(energy(c) for c in u.inlets),
                tuple(energy(c) for c in u.outlets),
                self.heats(u),
                self.works(u),
            )
            for u in self.e.units
            if u.balanced
        ]

    def energy_checks(self) -> list[CheckResult]:
        if self.e.energy is None:
            reason = "the policy carries no energy_check (ADR 0063 D6)"
            return [
                unsupported(
                    id="energy_balance.all",
                    category="energy_balance",
                    subject="flowsheet",
                    reason=reason,
                )
            ]
        return list(energy_checks(self.e.energy, self.energy_units()))

    def unit_tolerance(self, instance: str) -> float | None:
        if self.e.energy is None:
            return None
        if self._energy_by_unit is None:
            # first match wins, as the scan it replaces
            self._energy_by_unit = {}
            for entry in self.energy_units():
                self._energy_by_unit.setdefault(entry.unit, entry)
        unit = self._energy_by_unit.get(instance)
        if unit is None:
            return None
        return energy_tolerance(
            self.e.energy,
            unit.duties,
            unit.works,
            [s.mass_flow for s in (*unit.inlets, *unit.outlets)],
        )

    def heat_directions(self) -> list[CheckResult]:
        """ADR 0065 D11's `heat_direction` rows (`verify/v2_heat.py`), on check (6)'s derived
        stream temperatures and the bound claims' point temperatures."""
        bound = {k: c for k, c in self.claims.items() if k not in self.unbound}
        points = {k: c.temperature for k, c in bound.items() if isinstance(c, ClaimedState)}
        reads = HeatReads(
            {c: tuple(self.at[a] for a in s.amounts) for c, s in self.streams.items()},
            {p.connection: p.temperature for p in self.stream_points},
            {point: self.inputs(point)[:-2] for point in self.e.points},
            points,
        )
        intervals = {u.instance: u.heat_ports for u in self.e.units}
        return heat_direction_checks(self.e.energies, self.at, intervals, reads.temperatures)

    # -- (5), (6): the verifier's own points --

    def point_checks(self) -> tuple[list[CheckResult], list[CheckResult]]:
        model = self.e.fresh_material()[0]
        entries = {
            p.point_id: p for p in (self.e.phase_report.points if self.e.phase_report else ())
        }
        found: list[CheckResult] = []
        asleep: set[str] = set()
        for point, (spec, variables) in self.e.points.items():
            values = self.inputs(point)
            count = len(values) - 2
            entry = entries.get(point)
            if _dormant(values[:count]):
                asleep.add(point)
                # ADR 0065 D6 (sheet C4): a point whose amounts read from the state are all
                # exactly 0.0 (signed zero normalised) is dormant: not evaluated, null in
                # reports, its row `not_applicable(ZERO_FLOW)`; nothing is opened (ruling
                # LINE07-W5b1c-F1). It holds no phase, so check (7) reads no label.
                found.append(
                    dormant(
                        id=f"phase_admissibility.{point}",
                        category="phase_admissibility",
                        subject=point,
                    )
                )
                self.labels[point] = ()
                continue
            claim = self.claims.get(point)
            if point in self.unbound or not isinstance(claim, ClaimedState):
                # ADR 0081 D1, D1.1: no bound claim, nothing judged
                reason = self.unbound.get(point, "claim_absent")
                found += [
                    unsupported(
                        id=f"phase_admissibility.{point}.{row}",
                        category="phase_admissibility",
                        subject=point,
                        reason=reason,
                    )
                    for row in _PHASE_ROWS
                ]
                continue
            labels = claim.signature
            self.labels[point] = labels
            if entry is None:
                found.append(
                    unsupported(
                        id=f"phase_admissibility.{point}",
                        category="phase_admissibility",
                        subject=point,
                        reason="no phase_report entry",
                    )
                )
                continue
            state = self._phase_point(point, spec, variables, values, claim)
            # the point's own composition, by the solver's key: no point is compiled on `model`
            composition = model.composition(self.e.solver_model.point_composition(point).key)
            provider = composition.provider
            context = EvaluationContext(composition.method, provider.describe().data_sha256)
            records = model.components(composition.key)
            law = self.reactor_law(point, model)
            if law is not None:  # phase equilibrium is judged at the amounts the reactions leave
                state = replace(state, n=_leaving(state))
                reads = read_claim(provider, context, claim, {LN_PHI})
                mixture = claimed_mixture(getattr(provider, "face", None), records, claim, reads)
                feeds = inlets_of(law, values[:count])
                found += equilibrium_checks(point.partition("#")[0], law, feeds, mixture)
            found += self._rate_rows(point, provider, context, records, claim)
            found += self._path_rows(point, composition, records, claim)
            found += phase_check(provider, state, entry, context)
        if self.e.phase_report is not None:
            found.append(_reconciled(entries.keys(), self.e.points.keys(), asleep))
        return found, self._stream_rows(found, model)

    def _rate_rows(
        self,
        point: str,
        provider: Any,
        context: EvaluationContext,
        records: Records,
        claim: ClaimedState,
    ) -> list[CheckResult]:
        """V6 at a unit's point `rx` (`verify/rate_check.py`); none for a unit without rates."""
        name, _, local = point.partition("#")
        unit = next((u for u in self.e.units if u.instance == name and u.rates), None)
        if unit is None or local != "rx":
            return []
        kinetic = KineticUnit(
            name,
            unit.parameter("volume", self.at),
            unit.rates,
            {rate.extent: self.at[rate.extent] for rate in unit.rates},
            KIND_TOLERANCE["molar_flow"],
            frozenset(r for held, r in self.e.resting if held == name),
        )
        reads = read_claim(provider, context, claim, wanted(unit.rates))
        return rate_checks(
            kinetic, claimed_mixture(getattr(provider, "face", None), records, claim, reads)
        )

    def _path_rows(
        self, point: str, composition: Any, records: Records, claim: ClaimedState
    ) -> list[CheckResult]:
        """V7 at the last node of a plug-flow reactor (`verify/plug_flow_check.py`), with
        `rate_at_rest` at its outlet and, for an isothermal one, `isothermal`."""
        name, _, local = point.partition("#")
        unit = next((u for u in self.e.units if u.instance == name), None)
        if unit is None or unit.path is None:
            return []
        if local.rpartition(".")[2] != str(len(unit.path.extents[0])):
            return []
        fed = [self.streams[c] for c in unit.inlets]
        out = self.streams[unit.outlets[0]]
        feed = tuple(sum(self.at[s.amounts[k]] for s in fed) for k in range(len(out.amounts)))
        enthalpy = math.fsum(self.mass_flow(s) * self.at[s.h] for s in fed)
        held = unit.path.temperature
        plug = PlugUnit(
            name,
            unit.path.elements,
            unit.parameter("volume", self.at),
            unit.rates,
            feed,
            enthalpy,
            self.mass_flow(out) * self.at[out.h] - enthalpy,
            claim.pressure,
            None if held is None else self.at[held],
            claim.temperature,
            outlet_extents(unit.path, self.at),
        )
        total = math.fsum(self.at[n] for n in out.amounts)
        fractions = {
            c: self.at[n] / total for c, n in zip(out.components, out.amounts, strict=True)
        }
        resting = frozenset(r for held_by, r in self.e.resting if held_by == name)
        kinetic = KineticUnit(name, plug.volume, unit.rates, {}, 0.0, resting)
        phase = claim.signature[0].partition(".")[0]
        method = (composition.provider, records, phase, composition.method)
        held_at = (
            []
            if plug.temperature is None
            else [isothermal_check(plug, *method, self.unit_tolerance(name))]
        )
        return [
            discretisation_check(plug, *method),
            *held_at,
            *rest_checks(kinetic, fractions, claim.pressure),
        ]

    def _stream_rows(self, phase: list[CheckResult], model: MaterialModel) -> list[CheckResult]:
        """Check (6)'s row per connection, from check (5)'s rows `phase` (ADR 0081 D5), each
        under its producer's method in the revision; the derived states of those that passed are
        `stream_points`."""
        streams, sources = self._stream_sources(phase, model)
        checks, derived = stream_point_checks(model, streams, sources)
        rows = [
            _under(
                check,
                [model.composition(stream.substream).method],
                self.assigned.of_stream(stream.connection),
            )
            for stream, check in zip(streams, checks, strict=True)
        ]
        passed = {check.subject for check in rows if check.result == "pass"}
        self.stream_points = tuple(s for s in derived if s.connection in passed)
        return rows

    def _phase_point(
        self,
        point: str,
        spec: Sequence[tuple[str, str]],
        variables: Sequence[str],
        values: tuple[float, ...],
        claim: ClaimedState,
    ) -> PhasePoint:
        """Check (5)'s state of the bound point `point` (kept in `phase_points`): the claim's
        floats as given, its slots in signature order, its spec row's flow and tolerance."""
        count = len(values) - 2
        labels = claim.signature
        temperature = claim.temperature
        quantity, kind = spec[0]
        flow, tolerance = None, None
        if quantity in ("h", "s"):
            width = len(claim.slots[0].n)  # below `count` where a reactor has several inlets
            masses = [
                mass
                for k in range(0, count, width)
                for mass in self._masses(variables[k : min(k + width, count)])
            ]
            factor = {
                "specific": math.fsum(m * n for m, n in zip(masses, values[:count], strict=True)),
                "molar": math.fsum(values[:count]),
            }.get(kind.split("_")[0], 1.0)
            flow = (quantity, values[count] * factor)
            unit_tau = self.unit_tolerance(point.split("#")[0])
            if unit_tau is not None:
                tolerance = unit_tau if quantity == "h" else unit_tau / temperature
        elif quantity == "beta":  # β* from x, its row in mol/s (W3 rulings §17.7)
            flow, tolerance = (quantity, values[count]), KIND_TOLERANCE["molar_flow"]
        # ADR 0081 D4: the claim's floats as given (no Newton step); P is x's (D1.1)
        roots = tuple(slot.root for slot in claim.slots)
        state = PhasePoint(
            point,
            values[:count],
            temperature,
            claim.pressure,
            # the claimed slots' totals in signature order (summed from +0.0 in component
            # order, as the opening's `amounts`)
            tuple(zip(labels, (_total(slot.n) for slot in claim.slots), strict=True)),
            flow,
            tolerance,
            # the slots' held roots (a `single` method's root identity, F5-W2c-1); none for
            # a faceless point
            () if None in roots else cast(tuple[int, ...], roots),
            # each claimed slot's component amounts in signature order (read at C > 1 only;
            # finding F6-W5b1-F1)
            tuple(slot.n for slot in claim.slots),
        )
        self.phase_points[point] = state
        return state

    def _stream_sources(
        self, found: Sequence[CheckResult], model: MaterialModel
    ) -> tuple[list[StreamPointInput], dict[str, StreamSource]]:
        """Check (6)'s inputs per connection from `x`, and each flowing connection's source
        (ADR 0081 D5; kept with its kind in `stream_sources` and `sources`)."""
        streams = [self.stream_input(s) for s in self.e.streams]
        sources: dict[str, StreamSource] = {}
        kinds: list[tuple[str, str]] = []
        for stream, inputs in zip(self.e.streams, streams, strict=True):
            if _dormant(inputs.n):
                continue
            source = self.source(stream, found, model.composition(stream.substream).provider)
            kinds.append((stream.connection, "rediscovered" if source is None else source.kind))
            if source is not None:
                sources[stream.connection] = source
        self.stream_sources = tuple(kinds)
        self.sources = sources
        return streams, sources

    def source(
        self, stream: StreamSlots, phase: Sequence[CheckResult], provider: Any
    ) -> StreamSource | None:
        """ADR 0081 D5: the source of the flowing connection `stream`, (a) a non-dormant point
        of its producer whose amount inputs are its amounts, at its P bitwise, else (b) a routed
        port of such a point carrying its amounts, else `None` (c)."""
        producer = next((u for u in self.e.units if stream.connection in u.outlets), None)
        if producer is None:
            return None
        pressure = _bits(self.at[stream.pressure])
        sourcing = _Sourcing(stream, producer, phase, provider)

        def flowing(point: str) -> bool:
            spec = self.e.points[point][0]
            values = self.inputs(point)
            count = len(values) - 2
            at = count + [name for name, _ in spec].index("P")
            return not _dormant(values[:count]) and _bits(values[at]) == pressure

        for point, (_, variables) in self.e.points.items():
            if point.split("#")[0] != producer.instance:
                continue
            if tuple(variables[: len(variables) - 2]) == stream.amounts and flowing(point):
                return self.sourced("point", point, sourcing, None)
        found = self.ports.get(tuple(stream.amounts))
        if found is None or found[0] != producer.instance or not flowing(found[1]):
            return None
        return self.sourced("routed", found[1], sourcing, found)

    def sourced(
        self,
        kind: Literal["point", "routed"],
        point: str,
        sourcing: _Sourcing,
        port: tuple[str, str, str] | None,
    ) -> StreamSource:
        """D5's parent rule and members for the source `point` of `sourcing.stream` (module
        docstring)."""
        claim = self.claims.get(point)
        prefix = f"phase_admissibility.{point}"
        rows = [c for c in sourcing.phase if c.id == prefix or c.id.startswith(f"{prefix}.")]
        evaluation = self.evaluations.get(point)
        indices: tuple[int, ...] | None = None
        if isinstance(claim, ClaimedState):
            if port is None:
                indices = tuple(range(len(claim.slots)))
            elif self.routing[port[0]].reason is None:
                indices = self.routing[port[0]].members.get(port[2])
        verified = self._verified(point, claim, rows, evaluation, indices)
        state: Literal["verified", "unverified", "absent"] = (
            "absent" if isinstance(claim, str) else "verified" if verified else "unverified"
        )
        members: tuple[SourceSlot, ...] = ()
        families: tuple[str, ...] = ()
        if verified:
            assert isinstance(claim, ClaimedState) and evaluation is not None
            assert indices is not None
            members = tuple(
                SourceSlot(
                    j,
                    claim.signature[j],
                    claim.slots[j].n,
                    evaluation.phase_enthalpies[_evaluated_slot(claim, evaluation, j)],
                )
                for j in indices
            )
            # the point's own candidates (its registration succeeded, so this does not refuse)
            families = tuple(p.family for p in candidates_of(sourcing.provider))
        description = sourcing.provider.describe()
        return StreamSource(
            kind,
            point,
            state,
            claim.temperature if isinstance(claim, ClaimedState) else math.nan,
            members,
            self.mass_flow(sourcing.stream),
            self.producer_tolerance(sourcing.producer),
            description.domain.get("T"),
            families,
        )

    def _verified(
        self,
        point: str,
        claim: ClaimedState | str | None,
        rows: Sequence[CheckResult],
        evaluation: PointEvaluation | None,
        indices: tuple[int, ...] | None,
    ) -> bool:
        """D5's parent rule for the source `point`: a bound claim whose check (2) passed and
        whose check (5) rows exist and none failed, a fresh evaluation with one enthalpy per
        claimed slot, and the source's members known."""
        if not isinstance(claim, ClaimedState) or point in self.unbound:
            return False
        if self.state_results.get(point) != "pass" or not rows:
            return False
        # a row that does not apply (a TP point's `spec`, a one-phase `equilibrium`) is not
        # a failure of the parent (DECISION VS1-WO3-1)
        if not all(c.result in ("pass", "not_applicable") for c in rows):
            return False
        if evaluation is None or len(evaluation.phase_enthalpies) != len(claim.slots):
            return False
        return indices is not None

    def producer_tolerance(self, unit: UnitTerms) -> float | None:
        """τ_E of the producer `unit` (ADR 0063 D6), as `unit_tolerance` forms a balanced
        unit's: its duties, works and every stream's ṁ, inlets first."""
        if self.e.energy is None:
            return None
        return energy_tolerance(
            self.e.energy,
            self.heats(unit),
            self.works(unit),
            [self.mass_flow(self.streams[c]) for c in (*unit.inlets, *unit.outlets)],
        )

    def _masses(self, amounts: Sequence[str]) -> tuple[float, ...]:
        if self._molar_masses is None:
            # first match wins, as the scan it replaces
            self._molar_masses = {}
            for stream in self.e.streams:
                self._molar_masses.setdefault(tuple(stream.amounts), stream.molar_masses)
        try:
            return self._molar_masses[tuple(amounts)]
        except KeyError:
            raise ValueError(f"no connection carries the amounts {amounts}") from None

    # -- ADR 0081 D6: the audit --

    def audit(self, override: ClaimOverride | None) -> list[CheckResult]:
        """D6's four rows (module docstring) on a third fresh composition: per non-dormant
        point `audit.rediscovery`, `audit.stability` and `audit.scan`, per sourced connection
        `audit.stream_point`. `override` is the tests' seam on the rediscovered states."""
        built = self.e.fresh_material()
        model = built[0]
        # the fresh compile registers the points on the audit's model
        self.e.fresh_compile(built)
        found: dict[str, ClaimedState | str] = {}
        for point in self.claims:
            found[point] = self._rediscovered(model, point)
        if override is not None:
            found = dict(override(found))
        checks: list[CheckResult] = []
        for point, claim in self.claims.items():
            checks += self._audited(model, point, claim, found)
        for connection, source in self.sources.items():
            checks.append(self._stream_audit(model, connection, source))
        return checks

    def _rediscovered(self, model: MaterialModel, point: str) -> ClaimedState | str:
        """ADR 0064 D1's unrestricted flash of `point` at x on the audit's model: its state, or
        the refusal's message."""
        spec = self.e.points[point][0]
        values = self.inputs(point)
        pressure = values[len(values) - 2 + [name for name, _ in spec].index("P")]
        try:
            # ADR 0064 D1's unrestricted flash at x
            model.open(point, values)
            evaluation = model.evaluate(point, values)
        except (DomainError, StatePointRefusedError) as error:
            return str(error)
        return state_of(model.signature(point) or (), evaluation, pressure)

    def _audited(
        self,
        model: MaterialModel,
        point: str,
        claim: ClaimedState | str,
        found: Mapping[str, ClaimedState | str],
    ) -> list[CheckResult]:
        """D6's rediscovery, stability and scan rows of the claimed `point`, or the three
        unsupported when it has no bound, judged claim."""
        state = self.phase_points.get(point)
        if point in self.unbound or not isinstance(claim, ClaimedState) or state is None:
            reason = self.unbound.get(point, "claim_absent")
            if isinstance(claim, ClaimedState) and point not in self.unbound:
                reason = "no phase_report entry"
            return [
                unsupported(
                    id=f"audit.{row}.{point}",
                    category="phase_admissibility",
                    subject=point,
                    reason=reason,
                )
                for row in ("rediscovery", "stability", "scan")
            ]
        face = model.phase_face(point)
        checks = [rediscovery_check(point, *_on_branches(face, claim, found[point]))]
        checks += audit_checks(model.point_composition(point).provider, state)
        return checks

    def _stream_audit(
        self, model: MaterialModel, connection: str, source: StreamSource
    ) -> CheckResult:
        """D6's `audit.stream_point` row of the sourced `connection`: its reflash at x against
        its verified source's claim, or unsupported when the source is not verified."""
        stream = self.streams[connection]
        parent = self.claims.get(source.point)
        check_id = f"audit.stream_point.{connection}"
        if source.state != "verified" or not isinstance(parent, ClaimedState):
            reason = f"stream_point_unsourced({connection}, {source.point})"
            return unsupported(
                id=check_id, category="bounds_and_domain", subject=connection, reason=reason
            )
        inputs = self.stream_input(stream)
        try:
            _, evaluation, signature = reflash(model, inputs)
            state_found: ClaimedState | str = state_of(signature, evaluation, inputs.pressure)
        except (DomainError, StatePointRefusedError) as error:
            state_found = str(error)
        face = model.phase_face(source.point)
        parent, state_found = _on_branches(face, parent, state_found)
        indices = {member.index for member in source.members}
        return stream_check(
            connection,
            parent.temperature,
            [parent.slots[member.index] for member in source.members],
            [slot for j, slot in enumerate(parent.slots) if j not in indices],
            state_found,
        )

    # -- (7): the units' one-sided checks --

    def work_sign(self, unit: UnitTerms, sign: float) -> CheckResult:
        """`bounds_and_domain.<unit>.work`: W has the sign `sign`, judged at the tolerance of the
        unit's own work row (F6-SAT-F2; ADR 0064 Amendment 11): a sign below the accuracy of W
        carries no information (a method whose liquid enthalpy ignores P makes a pump's W round-off
        about 0). An excess inside the tolerance is flagged; without the row it is 0."""
        excess = max(0.0, *(-sign * w for w in self.works(unit)))
        tolerance = self.e.row_tolerance.get(f"{unit.instance}.mch_work", 0.0)
        found = evaluated(
            id=f"bounds_and_domain.{unit.instance}.work",
            category="bounds_and_domain",
            subject=unit.instance,
            value=excess,
            tolerance=tolerance,
        )
        return replace(found, near_threshold=True) if 0.0 < excess <= tolerance else found

    def _single(self, instance: str) -> bool:
        """Whether `instance`'s method is `single` fluid: the fresh composition of its first
        point in `points` order (the default's for a unit without one), on one fresh model."""
        point = next((p for p in self.e.points if p.startswith(f"{instance}#")), None)
        model, provider = self._fresh_single
        if point is not None:
            provider = model.composition(self.e.solver_model.point_composition(point).key).provider
        return bool(provider.describe_method().fluid_model == "single")

    @functools.cached_property
    def _fresh_single(self) -> tuple[MaterialModel, Any]:
        return self.e.fresh_material()

    def unit_checks(self) -> list[CheckResult]:
        # Sheet §4.8 per machine: the sign s of the pressure rise and work (P_spec - P_I and W
        # have sign s, else the excess fails) and the inlet phase that is inadmissible; the
        # pump and compressor F6-W5b3's (DECISION F6-W5b3-5)
        machines = {_TURBINE: (-1.0, "LIQUID"), "std.compressor": (1.0, "LIQUID")}
        machines["std.pump"] = (1.0, "VAPOR")
        found: list[CheckResult] = []
        for unit in self.e.units:
            if unit.model_id not in machines:
                continue
            # Sheet §4.8, batch ruling 12 (review X08 F-1): under `single` no character test;
            # the unit's method's own `description.fluid_model` decides (F4-BND §4.7)
            single = self._single(unit.instance)
            sign, inadmissible = machines[unit.model_id]
            name = unit.instance
            inlet = self.streams[unit.inlets[0]]
            p_spec = unit.parameter("p_spec", self.at)
            found.append(
                evaluated(
                    id=f"bounds_and_domain.{name}.p_out",
                    category="bounds_and_domain",
                    subject=name,
                    value=max(0.0, -sign * (p_spec - self.at[inlet.pressure])),
                    tolerance=0.0,
                )
            )
            found.append(self.work_sign(unit, sign))
            # `0 < eta <= 1`, judged exactly (a parameter): v1's `outside`
            # (`verify/thermal.py` `_machine_bounds`; review F6F8-slice F-3).
            eta = unit.parameter("eta", self.at)
            found.append(
                evaluated(
                    id=f"bounds_and_domain.{name}.efficiency",
                    category="bounds_and_domain",
                    subject=name,
                    value=0.0 if 0.0 < eta <= 1.0 else (1.0 - eta if eta > 1.0 else 1.0),
                    tolerance=0.0,
                )
            )
            labels = self.labels.get(f"{name}#in")
            check_id = f"phase_admissibility.{name}.inlet"
            if single:
                found.append(
                    dormant(
                        id=check_id,
                        category="phase_admissibility",
                        subject=name,
                        reason="single fluid model: no character test (sheet §4.8)",
                    )
                )
                continue
            if labels is None:
                found.append(
                    unsupported(
                        id=check_id,
                        category="phase_admissibility",
                        subject=name,
                        reason="no inlet point",
                    )
                )
                continue
            held = inadmissible in labels
            found.append(
                CheckResult(
                    id=check_id,
                    category="phase_admissibility",
                    subject=name,
                    result="fail" if held else "pass",
                    reason=f"inadmissible_phase(inlet, {inadmissible})" if held else "",
                )
            )
        return found

    def outlet_checks(self) -> list[CheckResult]:
        """Amendment 9-5's check (7) of each unit with reactions: the most negative outlet amount,
        `max(0, -min)` (0.0 when every amount is >= 0)."""
        found = []
        for unit in self.e.units:
            if not (unit.reactions and unit.outlets):
                continue
            amounts = [self.at[a] for c in unit.outlets for a in self.streams[c].amounts]
            found.append(
                evaluated(
                    id=f"bounds_and_domain.{unit.instance}.outlet_amounts",
                    category="bounds_and_domain",
                    subject=unit.instance,
                    value=max(0.0, -min(amounts)),
                    tolerance=KIND_TOLERANCE["molar_flow"],
                )
            )
        return found


def _leaving(state: PhasePoint) -> tuple[float, ...]:
    """The amounts of all phases of `state`."""
    return tuple(map(math.fsum, zip(*state.compositions, strict=True)))


def _reconciled(
    reported: Iterable[str], compiled: Iterable[str], asleep: Iterable[str]
) -> CheckResult:
    """ADR 0064 Amendment VR (D7, ruling VR §3.2): `phase_admissibility.phase_report`, the count
    of the report's entries for a point not compiled (`unknown`) or dormant in `x` (`dormant`),
    at tolerance 0; on failure the reason lists both sets, each sorted by UTF-8 bytes."""
    ids = set(reported)
    unknown = ids - set(compiled)
    vanished = ids & set(asleep)
    check = evaluated(
        id="phase_admissibility.phase_report",
        category="phase_admissibility",
        subject="phase_report",
        value=float(len(unknown) + len(vanished)),
        tolerance=0.0,
    )
    if check.result == "pass":
        return check

    def listed(found: set[str]) -> str:
        return ", ".join(sorted(found, key=lambda point: point.encode("utf-8")))

    return replace(
        check,
        reason=(
            f"unreconciled phase_report entries: unknown [{listed(unknown)}], "
            f"dormant [{listed(vanished)}]"
        ),
    )


def _failed(check_id: str, category: Any, subject: str, reason: str) -> CheckResult:
    return CheckResult(
        id=check_id, category=category, subject=subject, result="fail", reason=reason
    )


def _under(check: CheckResult, composed: Iterable[str], assigned: str | None) -> CheckResult:
    """The row `check` of a point or stream, failed when a method id in `composed` is not the
    one the revision assigns (review F4 M-2)."""
    reason = mismatch(composed, assigned)
    return check if reason is None else _failed(check.id, check.category, check.subject, reason)


@dataclass(frozen=True)
class Certified:
    """The certificate and the verifier's measured side numbers (for reports and tests): the
    count of floats compared bitwise in check (2), the derived stream states of check (6)."""

    certificate: SolutionCertificate
    recomposed_floats: int
    stream_points: tuple[StreamPoint, ...]
    #: ADR 0081 D5: each flowing connection's source, `point`, `routed` or `rediscovered` (a
    #: side number outside the certificate).
    stream_sources: tuple[tuple[str, str], ...] = ()
    #: Side numbers the stream table reads (DECISION ST-V2-4): each `point` or `routed`
    #: connection's source with its members, the claims they index, and each balanced unit's
    #: energy terms as check (4) sums them.
    sources: Mapping[str, StreamSource] = field(default_factory=dict)
    claims: Mapping[str, ClaimedState | str] = field(default_factory=dict)
    energy_units: tuple[UnitEnergy, ...] = ()


def certify(
    evidence: V2Evidence,
    check_policy: CheckPolicy | None = None,
    *,
    claim_override: ClaimOverride | None = None,
    audit: bool = False,
    rediscovered_override: ClaimOverride | None = None,
) -> Certified:
    """D-S6's certificate of the run `evidence` describes (module docstring). The claims are
    captured first (ADR 0081 D1); `claim_override` is the tests' seam on them. `audit` adds ADR
    0081 D6's rows after the default ones (`_Verifier.audit`; on request only, never in a
    default run); `rediscovered_override` is the tests' seam on the audit's rediscovered
    states."""
    policy = check_policy or CheckPolicy()
    verifier = _Verifier(evidence)
    claims = verifier.capture()
    verifier.claims = dict(claims if claim_override is None else claim_override(claims))
    rows, points, regularity = verifier.compiled_checks()
    phase, streams = verifier.point_checks()
    rows = verifier.own_specifications(rows)
    checks = [
        *rows,
        *points,
        *verifier.material_checks(),
        *verifier.energy_checks(),
        *phase,
        *streams,
        *verifier.heat_directions(),
        *verifier.unit_checks(),
        *verifier.outlet_checks(),
    ]
    if audit:
        checks += verifier.audit(rediscovered_override)
    reason = regularity.ill_conditioned_reason or regularity.inconclusive_reason
    status, limitations = grade(
        checks, policy=policy, regularity_status=regularity.status, regularity_reason=reason
    )
    certificate = SolutionCertificate(
        certificate_id=f"cert-v2-{verifier.state_sha256[:12]}",
        model_version=evidence.model_version,
        constants_sha256=evidence.constants_sha256,
        policy_id=evidence.policy_id,
        plan_id="",
        target_state_sha256=verifier.state_sha256,
        check_policy_id=policy.policy_id,
        check_policy_sha256=policy.sha256,
        verification_status=status,
        false_success_detected=status == "FAILED" and evidence.outcome == "CONVERGED",
        checks=tuple(checks),
        regularity=regularity,
        solution_error_bound_scaled=regularity.solution_error_bound_scaled,
        phase_branch={},
        branch_provenance=(),
        transformations={},
        derivative_provenance={},
        independence_qualifications=(),
        limitations=(*limitations, *verifier.raised),
        statements=STATEMENTS,
        phase_report=evidence.phase_report,
    )
    return Certified(
        certificate,
        verifier.recomposed_floats,
        verifier.stream_points,
        verifier.stream_sources,
        verifier.sources,
        verifier.claims,
        tuple(verifier.energy_units()),
    )


def _asked(evaluate: Callable[[], Any]) -> tuple[Any, str]:
    """A fresh evaluation with its status; `None` with the typed reason where the external model of
    a unit has failed (review 2 of X27, ruling (a) 4)."""
    try:
        found = evaluate()
    except BlockFailedError as failed:
        return None, f"{failed.coded.code}({', '.join(failed.coded.params.values())})"
    return found, str(found.status)


def _unscreened(reason: str) -> RegularityEvidence:
    """Check (8) when the fresh compile gives no Jacobian: `INCONCLUSIVE(<reason>)` on the 1x1
    identity, so the run grades `UNVERIFIED` and the evidence still has its shape."""
    return replace(
        screen(sp.csc_matrix(sp.eye(1))), status="INCONCLUSIVE", inconclusive_reason=reason
    )
