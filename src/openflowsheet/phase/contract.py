"""The generalised phase-attempt contract, `F5-phase-contract-v3` (ADR 0064 D3, D4; LINE07-slice
D-S2, D-S4, SL-13).

A v2-compiled run is one equation-oriented block. This module owns its attempt loop and calls
`numerics/newton.py` on the whole compiled problem; it never goes through `orchestrator/region.py`
or the v1 plan (D-S2). ADR 0005 D2 to D7 carry over with "regime" read as "discrete coordinate"
(ADR 0064 D3), and the T03/T05b controller's generic parts are imported unchanged from
`orchestrator/phase_contract.py`: `decide` (precedence, restart gate, message grammar),
`WallObserver` (walls, candidates, patience), `check_opening`, `jacobian_pattern`.

**The attempt signature** is the tuple, in plan order, of (coordinate, point or instance, value
rendering) over the registered discrete coordinates: `phase_set` per state point (its value
`material.phase_id.render_phase_set`'s) and `zero_flow_form` per (instance, form) (`absent` or
`present`, ADR 0065 D7; D-S4). The plan order is the compiled problem's (`coordinates`).
**Adjacency** (target architecture §2.2.3): a phase set's lattice is the product of its count
chains, one per family and qualifier, so its step between two sets is the sum over chains of the
count differences; `zero_flow_form`'s is one between `absent` and `present`. Two signatures are
adjacent when every coordinate is at most one step apart and at least one differs; with one
two-candidate point and no other coordinate this is ADR 0005 D2's `LIQUID — TWO_PHASE — VAPOR`.

**The K03 core's view of a signature.** `solve_newton` compares signatures for equality and its
trace writes them as `[[key, value], ...]`; the core receives `(f"{coordinate}:{subject}",
rendering)` per entry (`core_signature`), which is injective on this module's signatures because
the coordinate ids hold no `:`.

**One attempt.** *Opening* (ADR 0064 D4): at the initializer's state every `phase_set` point runs
D1's unrestricted flash (`MaterialModel.open`); a restart opens only the points whose value
changed, at the restart state, where the flash reproduces the candidate's value (checked before
the attempt opens: D6's `active_set`). `zero_flow_form` is evaluated at every opening, at a
restart after those points open (F6-W4b3b ruling R3); the problem applies the swap of every
`present` form (`open_forms`, ADR 0065 D7). A problem with `zero_flow_form` coordinates then
re-seeds every released label target (`reopen`, ADR 0065 D8, ruling R1: a target a label row
wrote that no present form labels) before routing, and the attempt opens at the state it
returns; at a restart each point opened dormant before it is opened again there (default (iv)).
*Screen* (ADR 0005 D3): a trial at which a `zero_flow_form` differs reports the frozen signature
with those forms flipped and evaluates no point (ruling R2: zero flow first). Every other trial
except the opening state is screened point by point at its frozen set; a point is flagged when
its evaluation is refused by the method (a VAPOR below saturation outside the legacy band,
Q5.R5's admissibility decision), when an indicator is negative (ADR 0064 D5,
`phase/indicators.py`: read at every π with an inactive candidate, none at π = C + 1;
C = 1 in closed form, C > 1 tracked, where an `indicator_untracked` slot is never read as a sign and
falls to the closure's full trial search, whose witness flags), or at π ≥ 2 when a phase's amount is
negative. A flagged point asks the kernel (`MaterialModel.discover`, the opening's flash); if its
set differs the trial reports the changed signature and the core rejects it `phase_update_required`.
The residual is never altered and the screen never selects. *Closure* (ADR 0005 D4): at a converged
state each point's active set is tested by `phase.stability` (the screen's function) and its
amounts; an inadmissible point restarts in the kernel's set (`closure_projection`). First, the
`zero_flow_form` coordinate is recomputed at the converged state: a form whose value differs in
either direction restarts in the adjacent signature (`closure_projection`, cause
`kernel_disagrees(<instance:form>, <value>)`: the exact dormancy test is this coordinate's
kernel). Last, at an admissible state, each swapped row the problem tests (the unit's own, not a
specification's; sheet C5) is evaluated against its tolerance (ADR 0012 D4 (c)): the first that
fails closes the solve `SPECIFICATION_CONFLICT`, `zero_flow_conflict(<row>)`, with no restart (the
retained rows fix its value; T05b spec §7.8 (iv) 2, as v1's `region_problem._swapped_row_test`).
*Blocked* (W3 rulings §8, R1-4): a `BOUND_BLOCKED` whose blockers are one slot's amounts at a point
the kernel still holds is read as that slot's disappearance when the kernel at the blocked
direction's full step, with that slot's outlet set to zero, drops exactly that slot (`blocked`,
cause `vanishing_slot(<point>, <label>)`); otherwise the kernel's disagreement decides as before.
The blockers are those of the exact direction: an id of `blocked_by` whose `blocked_direction`
entry is `+0.0` is on R-064's Z* and is not one (W3 rulings §24.4).
*Controllers* (ADR 0065 D10, F6-WO7b): `controller_regime` per `std.pid` instance opens
`tracking` (`units_v2.controller`); its step is `controller.step`'s, and the problem is told each
regime when it changes (`open_regime`). After the routings, a controller whose regime does not
close at the converged state (`controller.transition`, the `controller_reading` there) restarts
in the regime the transition opens, cause `controller_regime_changed(<instance>)`, every other
coordinate as frozen. A move of one controller clears the other controllers' visited regimes (the
move changed their problem), and a joint regime (every controller's) this solve opened before ends
it `ACTIVE_SET_CYCLING` (ADR 0005's cycle status, `controller.exhausted`); a closed regime's ADR
0007 D2.4 flag is its `near_threshold` entry.
*Recurrence* (F6-SAT ruling 1, item 4; ADR 0064 Amendment 11): under the policy's `cycle_rule`
`no_repeated_signature_without_progress`, a restart into a signature this solve has attempted that
differs from the frozen one in `phase_set` entries only opens iff the scaled residual norm at its
opening is at most `RECURRENCE_THETA` times the norm at that signature's last opening
(`_recurrence`); otherwise the solve ends `ACTIVE_SET_CYCLING` as under `no_repeated_signature`.
*Restart selection*: among the most recent line search's phase-rejected trials, the largest-α
one whose signature is adjacent, else the largest-α one (T03 §4.5). Every attempt rebuilds its
`Problem`, its wall observer and every factorization (ADR 0005 D5); its `jacobian_pattern` is the
compiled problem's structural pattern at the attempt's openings, so a pattern that changes with
the signature (an inactive phase's rows are structural zeros; dT/ds is +0.0 at π = 2) changes
between attempts and never within one.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from contextlib import suppress
from dataclasses import dataclass, field, replace
from typing import Any, Final, Protocol, cast

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp

from openflowsheet.canonical import state_sha256
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import (
    MaterialModel,
    SetChangedError,
    StatePointRefusedError,
)
from openflowsheet.material.phase_id import PhaseId, PhaseSet, render_phase_set
from openflowsheet.numerics.newton import (
    Evaluation,
    JacobianUnavailableError,
    NewtonResult,
    Problem,
    TrialMap,
    solve_newton,
)
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import (
    AttemptSignature,
    Counters,
    SolveOutcome,
    SolvePolicy,
    Trace,
)
from openflowsheet.orchestrator.contract_dispatch import v2_compiled_refusal
from openflowsheet.orchestrator.phase_contract import (
    Candidate,
    Conversion,
    Decision,
    OpeningRefusal,
    OpeningRequirement,
    OpeningState,
    WallObserver,
    check_opening,
    decide,
    format_signature,
    jacobian_pattern,
    restart_message,
)
from openflowsheet.phase.indicators import UNTRACKED, Indicators
from openflowsheet.phase.observations import observed_direction, screen_values
from openflowsheet.phase.types import EquilibriumResult, StabilityReport
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import controller
from openflowsheet.units_v2.routing import Assignment, Routed, distance, toward

__all__ = [
    "CONTROLLER_REGIME",
    "PHASE_ROUTING",
    "PHASE_SET",
    "ZERO_FLOW_FORM",
    "AttemptRecord",
    "CompiledProblem",
    "ContractRefusedError",
    "ContractResult",
    "Slot",
    "adjacent",
    "core_signature",
    "rendered",
    "select_restart",
    "solve",
]

#: ADR 0064 D3's coordinate (F5-S2a's descriptor) and D-S4's (F6-S1's descriptor).
PHASE_SET: Final = "phase_set"
ZERO_FLOW_FORM: Final = "zero_flow_form"
#: ADR 0065 D9's coordinate (F6-W4b2): per routing unit instance, its `routing.Assignment`.
PHASE_ROUTING: Final = "phase_routing"
#: ADR 0065 D10's coordinate (F6-WO7b): per `std.pid` instance, its regime.
CONTROLLER_REGIME: Final = controller.COORDINATE
#: Every solve's opening regime (Q5.A11 (b), (c)).
_OPENS: Final = controller.REGIMES[0]
#: ADR 0064 Amendment 11: the `cycle_rule` `_recurrence` acts under, and its θ: an opening's scaled
#: residual norm against the norm at the signature's last opening (F6-SAT ruling 1, item 4).
WITHOUT_PROGRESS: Final = "no_repeated_signature_without_progress"
RECURRENCE_THETA: Final = 0.1
#: ADR 0065 D7: `zero_flow_form`'s values.
ZERO_FLOW_VALUES: Final = ("absent", "present")
#: The identity the six opening checks compare (ADR 0005 D6): one compiled problem per solve, so
#: model version, constants, plan step and scale segment cannot differ between its attempts.
_ONE_PROBLEM: Final = "v2-compiled"
#: X08 review ruling 1 (Q3): the `root_absent` prefix of a flash's message (`phase/multiphase`),
#: behind the point id the material model puts in front of it.
_ROOT_ABSENT: Final = re.compile(
    r"^(?P<point>[^\s:]+): (?:.*\W)?root_absent: (?P<label>\S+) root (?P<root>\d+) is absent"
)

#: W3-R1-2: the point id a material `DomainError` names in front of its reason (as
#: `revision_run._POINT_PREFIXED`).
_POINT: Final = re.compile(r"(?P<point>[^\s:#]+#[^\s:]+): ")

type Entry = tuple[str, str, str]


class ContractRefusedError(Exception):
    """A typed refusal before any attempt opens (`construct_unavailable`)."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(coded.code)
        self.coded = coded


class _OpenRefusedError(StatePointRefusedError):
    """D5 item 3 (W3-RV-1-F1): a `StatePointRefusedError` from a restart's `model.open`
    (`_reopen`), with the same `coded` and the `point` it refused; `_restart_opening` reads it as
    the restart's refusal. Still a `StatePointRefusedError` for any other catcher."""

    def __init__(self, coded: Coded, point: str) -> None:
        super().__init__(coded)
        self.point = point


@dataclass(frozen=True, slots=True)
class Slot:
    """One coordinate of an attempt signature: the coordinate id, the point or instance, and the
    value (a phase set for `phase_set`, `absent`/`present` for `zero_flow_form`, an
    `Assignment` for `phase_routing`)."""

    coordinate: str
    subject: str
    value: PhaseSet | str | Assignment

    def entry(self) -> Entry:
        if self.coordinate == PHASE_SET:
            return (self.coordinate, self.subject, render_phase_set(cast(PhaseSet, self.value)))
        if self.coordinate == PHASE_ROUTING:
            return (self.coordinate, self.subject, cast(Assignment, self.value).render())
        return (self.coordinate, self.subject, cast(str, self.value))


type Signature = tuple[Slot, ...]


def rendered(signature: Signature) -> tuple[Entry, ...]:
    """The signature as ADR 0064 D3 writes it: (coordinate, point or instance, rendering)."""
    return tuple(slot.entry() for slot in signature)


def core_signature(signature: Signature) -> AttemptSignature:
    """The K03 core's view (module docstring): `(coordinate:subject, rendering)` per entry."""
    return tuple(
        (f"{coordinate}:{subject}", value) for coordinate, subject, value in rendered(signature)
    )


def _step(a: Slot, b: Slot) -> int:
    """The lattice distance of one coordinate (module docstring)."""
    if a.coordinate == PHASE_SET:
        chains: dict[tuple[str, str | None], int] = {}
        for phase in cast(PhaseSet, a.value):
            key = (phase.family, phase.qualifier)
            chains[key] = chains.get(key, 0) + 1
        for phase in cast(PhaseSet, b.value):
            key = (phase.family, phase.qualifier)
            chains[key] = chains.get(key, 0) - 1
        return sum(abs(count) for count in chains.values())
    if a.coordinate == PHASE_ROUTING:
        return distance(cast(Assignment, a.value), cast(Assignment, b.value))
    if a.coordinate == CONTROLLER_REGIME:
        return controller.step(cast(str, a.value), cast(str, b.value))
    return 0 if a.value == b.value else 1


def adjacent(frozen: Signature, other: Signature) -> bool:
    """ADR 0005 D2 read with discrete coordinates: the same coordinates in the same order, every
    one at most one step apart, at least one differing."""
    if [(s.coordinate, s.subject) for s in frozen] != [(s.coordinate, s.subject) for s in other]:
        return False
    steps = [_step(a, b) for a, b in zip(frozen, other, strict=True)]
    return all(step <= 1 for step in steps) and any(step == 1 for step in steps)


def select_restart(
    candidates: Sequence[Candidate], frozen: Signature, signatures: Mapping[Any, Signature]
) -> Candidate | None:
    """T03 §4.5 / ADR 0005 D4: the first (largest-α) candidate whose signature is adjacent to the
    frozen one, else the first; `signatures` maps a core signature back to its slots."""
    if not candidates:
        return None
    for candidate in candidates:
        if adjacent(frozen, signatures[candidate.signature]):
            return candidate
    return candidates[0]


class CompiledProblem(Protocol):
    """What the contract needs of a v2-compiled problem (the slice's compiler, SL-11/SL-15, or a
    hand-built problem). `residual`, `jacobian` and `pattern` hold at the points' current
    openings in `model`; `residual` and `jacobian` raise `DomainError` where a point refuses."""

    @property
    def variable_ids(self) -> tuple[str, ...]: ...
    @property
    def row_ids(self) -> tuple[str, ...]: ...
    @property
    def scaling(self) -> Scaling: ...
    @property
    def row_tolerance(self) -> Mapping[str, float]: ...
    @property
    def lower_bounds(self) -> Mapping[str, float]: ...
    @property
    def model(self) -> MaterialModel: ...
    @property
    def coordinates(self) -> tuple[tuple[str, str], ...]:
        """The signature's (coordinate, point or instance) in plan order."""
        ...

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]: ...
    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str: ...
    def residual(self, x: npt.NDArray[np.float64]) -> Sequence[float]: ...
    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.spmatrix | npt.NDArray[np.float64]: ...
    def open_forms(self, present: frozenset[str]) -> None:
        """ADR 0065 D7: apply the swap of the forms `present` (`<instance>:<form>`) from now on;
        `row_ids`, `scaling`, `row_tolerance` and `pattern` follow. Called only when the present
        set changes, so a problem whose forms are never `present` need not implement it."""
        ...

    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Routed:
        """ADR 0065 D9: Q4.R13's routing of `instance`'s routed point at `x` (`routing.route` on
        the point's phases there: the flash's answer at `x`, in its canonical order). Called
        only when `coordinates` hold `phase_routing`."""
        ...

    def open_routing(self, instance: str, assignment: Assignment) -> None:
        """ADR 0065 D9: route `instance`'s point by `assignment` from now on (the routed ports'
        rows read the assigned phases); fixed for the attempt."""
        ...

    def reopen(
        self, x: npt.NDArray[np.float64], present: frozenset[str]
    ) -> npt.NDArray[np.float64]:
        """ADR 0065 D8 (F6-W4b3b ruling R1): `x` with every released label target re-seeded (a
        target a label row wrote that no form in `present`, `<instance>:<form>`, labels), and
        `x` itself when it seeds nothing. It writes only those `h` (or `T`) coordinates and the
        owned variables a `unit_code` seed returns, evaluates points at the openings the
        contract has made (never `model.open`), and raises its own refusal, which the contract
        does not catch. Called once per opening and only when `coordinates` hold
        `zero_flow_form`, so a problem without forms need not implement it."""
        ...

    def settle(self, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        """ADR 0065 D7 (LINE07-X08 ruling 11): `x` with each present label row and each
        `copy_inlet` unit's copy row made exact (the target takes its source's value, or
        `+0.0`), in plan order; `x` itself when nothing changes. Called on a converged attempt's
        x before closure reads it, and only when implemented (no F5 problem implements it)."""
        ...

    @property
    def trial_map(self) -> TrialMap | None:
        """W3 rulings §15.4: the map each Newton trial of an attempt goes through
        (`Problem.trial_map`), or `None`; read only when implemented."""
        ...

    def phase_amounts(
        self, vid: str, x: npt.NDArray[np.float64]
    ) -> Sequence[tuple[str, str, float]]:
        """X08 review ruling 1 (Q1), DECISION LINE07-X08-WO4-Q4: `(point, phase, amount)` of each
        phase whose amount variable `vid` is, at `x` (empty when it is none). Read on a terminal
        `BOUND_BLOCKED` attempt's `blocked_by`, and only when implemented."""
        ...

    def controller_reading(self, instance: str, x: npt.NDArray[np.float64]) -> controller.Reading:
        """ADR 0065 D10: `instance`'s controller at `x` (Q5.R9's sigma, e = sp - pv, out, the
        limits, the two signals' tolerances). Called only when `coordinates` hold
        `controller_regime`."""
        ...

    def open_regime(self, instance: str, regime: str) -> None:
        """ADR 0065 D10: `instance`'s row is `regime`'s from now on (`tracking` the declared
        row); `row_ids`, `scaling`, `row_tolerance` and `pattern` follow. Called only when the
        regime changes."""
        ...

    def swapped_rows(self, x: npt.NDArray[np.float64]) -> Sequence[tuple[str, float, float]]:
        """ADR 0012 D4 (c): `(row, value, tolerance)` of each tested swapped row at `x`, in
        signature order (called only while a form is present)."""
        ...

    def pattern(self) -> Sequence[tuple[str, str]]:
        """The structural (row id, column id) entries at the current openings."""
        ...


@dataclass(frozen=True)
class AttemptRecord:
    """ADR 0005 D5/D7's attempt item: the signature, where the attempt opened (source, the
    chosen trial's (iteration, halving, α), the opening state's hash), the core's outcome and
    iterations, the decision and its cause and message, and the attempt's Jacobian pattern."""

    attempt: int
    signature: tuple[Entry, ...]
    opening_source: str
    opening_trial: tuple[int, int, float] | None
    opening_state_sha256: str
    core_outcome: SolveOutcome
    iterations: int
    decision: str
    cause: str
    message: str
    jacobian_pattern: Mapping[str, Any]
    core: str = "newton"
    #: X08 review ruling 1 (Q1): the numbers behind the attempt's cause, as computed: `iota:<point>:
    #: <label>` (D5's ι at the refused screen), `tm_min:<point>` (the closure's tm_min of the
    #: refused set), `swapped_row:<row>`, `amount:<point>:<label>` (a vanishing slot's amount at
    #: a `BOUND_BLOCKED` decision, DECISION LINE07-X08-WO4-Q4), `residual_norm` (the core's last
    #: ‖r‖∞ on a failure). Out of `render()`, every hash, certificate, R0 projection and bundle.
    observations: Mapping[str, float] = field(default_factory=dict)
    #: Ruling 1 (Q3): the rendered catalogued codes the attempt's screen or closure met
    #: (`indicator_untracked(<point>, <label>)`, `root_absent(<point>, <label>, <root>)`), in the
    #: order met. Out of `render()` and every serialization, as `observations`.
    notes: tuple[str, ...] = ()

    def render(self) -> str:
        signature = ", ".join(f"({c}, {s}, {v})" for c, s, v in self.signature)
        trial = (
            ""
            if self.opening_trial is None
            else " trial(it {}, halving {}, alpha {!r})".format(*self.opening_trial)
        )
        pattern = self.jacobian_pattern
        return (
            f"attempt {self.attempt} [{signature}] opened {self.opening_source}{trial} "
            f"at {self.opening_state_sha256[:12]}; {self.core} {self.core_outcome} after "
            f"{self.iterations} iterations; pattern nnz {pattern['nnz']} "
            f"{str(pattern['sha256'])[:12]}; {self.decision}"
            + (f": {self.message}" if self.message else "")
        )


@dataclass(frozen=True)
class NearestResult:
    """X08 review ruling 1 (Q2): the nearest valid result of a solve. `kind` is
    `converged_attempt` (the last attempt whose core converged: its settled x, at the signature
    the closure judged) or `accepted_step` (K03 §12.5's partial checkpoint: the last attempt's
    last accepted iterate). No admissibility claim beyond `kind`."""

    attempt: int
    kind: str
    x: npt.NDArray[np.float64]
    signature: tuple[Entry, ...]
    residual_norm: float


@dataclass(frozen=True)
class ContractResult:
    """The solve's end: outcome, state, the last attempt's signature, every attempt's record,
    each point's closure at a converged state, the message and the cumulative counters."""

    outcome: SolveOutcome
    x: npt.NDArray[np.float64]
    signature: tuple[Entry, ...]
    attempts: tuple[AttemptRecord, ...]
    closure: tuple[tuple[str, StabilityReport], ...]
    message: str
    counters: Counters
    #: How many screened point evaluations were flagged, by cause (`refused`: the method refused
    #: the frozen set; `indicator`: some ι < 0; `amount`: a negative phase amount at π = 2).
    flags: Mapping[str, int] = field(default_factory=dict)
    #: ADR 0007 D2.4's `near_threshold` on each routing (D9, Q4.R13), by unit instance: the
    #: router's flags at the last converged state, else at the last opening.
    near_threshold: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    #: Ruling 1 (Q2): the nearest valid result (`None` when the run was refused before any
    #: step, or its last attempt accepted none). Out of `render()` and every serialization.
    nearest: NearestResult | None = None

    @property
    def converged(self) -> bool:
        return self.outcome == "CONVERGED"

    def render(self) -> str:
        return "\n".join(
            [*(record.render() for record in self.attempts), f"{self.outcome} {self.message}"]
        )


class _Wall(WallObserver):
    """K03 §9.3's observer with the v3 restart selection (`select_restart`)."""

    def __init__(self, policy: SolvePolicy, run: _Run) -> None:
        super().__init__(policy)
        self._run = run

    def choose(self, frozen: AttemptSignature, *, items: AbstractSet[str]) -> Candidate | None:
        del frozen, items  # the v3 signature is the run's; no dormancy items under v3
        return select_restart(self.candidates, self._run.frozen, self._run.signatures)


class _Run:
    """One solve's state: the frozen signature, the signatures seen by their core view, and the
    `PathOps` the shared `decide` asks (T03 §4.6–§4.7)."""

    lifted = True

    def __init__(self, problem: CompiledProblem, policy: SolvePolicy) -> None:
        self.problem = problem
        self.policy = policy
        self.model = problem.model
        self.frozen: Signature = ()
        self.signatures: dict[Any, Signature] = {}
        self.closure: tuple[tuple[str, StabilityReport], ...] = ()
        #: The forms whose swap the problem applies (`open_forms`), and the closure's
        #: `zero_flow_conflict` row with its value, if any.
        self.forms: frozenset[str] = frozenset()
        self.conflict: tuple[str, float] | None = None
        #: Flagged screens by cause (`refused`, `indicator`, `amount`, `zero_flow_form`), over
        #: the whole solve.
        self.flags: dict[str, int] = {}
        #: Each routing's `near_threshold` flags (`ContractResult.near_threshold`).
        self.near_threshold: dict[str, tuple[str, ...]] = {}
        #: ADR 0065 D10: each controller's regimes opened since another one last moved, the joint
        #: regimes (`_joint_regime`) opened in this solve, the regime the problem applies
        #: (`open_regime`; the declared row is `tracking`'s), and the core signature of a
        #: conversion into a joint regime opened before (`controller.exhausted`).
        self.visited: dict[str, set[str]] = {}
        self.joint: set[tuple[str, ...]] = set()
        self.regimes: dict[str, str] = {}
        self.exhausted: AttemptSignature | None = None
        #: F6-SAT ruling 1, item 4: ‖S_F⁻¹ F‖_∞ at each attempted signature's last opening.
        self.opened_at: dict[AttemptSignature, float] = {}
        #: Ruling 1, per attempt (`begin`): the refused screens' ι and tm_min by trial state
        #: (its bytes), the closure's tm_min of an inadmissible point, and the notes met.
        self.refused_at: dict[bytes, dict[str, float]] = {}
        self.closure_observed: dict[str, float] = {}
        self.notes: dict[str, None] = {}

    def begin(self) -> None:
        """A new attempt: ruling 1's per-attempt observations and notes start empty."""
        self.refused_at, self.closure_observed, self.notes = {}, {}, {}

    def note_root_absent(self, message: str) -> None:
        """Ruling 1 (Q3): a flash's `root_absent` in `message` becomes the attempt's note."""
        found = _ROOT_ABSENT.search(message)
        if found is not None:
            point, label, root = found.group("point", "label", "root")
            self.notes[f"root_absent({point}, {label}, {root})"] = None

    def note_screen(self, point: str, indicators: Indicators) -> None:
        """Ruling 1 (Q3): each `indicator_untracked` slot of a screen becomes a note."""
        for untracked in indicators.untracked:
            self.notes[f"{UNTRACKED}({point}, {untracked.phase.render()})"] = None

    def observations(self, result: NewtonResult, decision: Decision) -> dict[str, float]:
        """Ruling 1 (Q1): the attempt's observations, from the decision's and from values the
        contract holds at it; nothing is computed for them but a `BOUND_BLOCKED` slot's amount,
        read through the problem's `phase_amounts` (DECISION LINE07-X08-WO4-Q4)."""
        found = dict(decision.observations)
        conversion = decision.conversion
        if conversion is not None and conversion.source == "phase_rejected_trial":
            opening = np.asarray(conversion.opening, dtype=np.float64)
            found.update(self.refused_at.get(opening.tobytes(), {}))
        elif conversion is not None and conversion.cause.startswith("inadmissible("):
            found.update(self.closure_observed)
        amounts = getattr(self.problem, "phase_amounts", None)
        if result.outcome == "BOUND_BLOCKED" and decision.kind == "terminal" and amounts:
            for vid in result.blocked_by:
                for point, label, value in amounts(vid, result.x):
                    found.setdefault(f"amount:{point}:{label}", value)
        if not result.converged:
            found["residual_norm"] = result.residual_inf
        return found

    def remember(self, signature: Signature) -> AttemptSignature:
        core = core_signature(signature)
        self.signatures[core] = signature
        return core

    # -- the screen and the kernel ----------------------------------------------------------------

    def _kernel(self, point: str, x: npt.NDArray[np.float64]) -> PhaseSet:
        return self.model.discover(point, self.problem.point_inputs(point, x)).signature

    def screen(self, x: npt.NDArray[np.float64]) -> tuple[Signature, str | None]:
        """ADR 0005 D3 at `x` (module docstring): the reported signature, and the first refusal
        of a point the kernel did not move."""
        reported = self._zero_flow_report(x)
        refused: str | None = None
        if reported != list(self.frozen):  # ruling R2: zero flow first, no point evaluated
            return tuple(reported), None
        for index, slot in enumerate(self.frozen):
            refused = self._screen_slot(index, slot, x, reported, refused)
        return tuple(reported), refused

    def _zero_flow_report(self, x: npt.NDArray[np.float64]) -> list[Slot]:
        """`screen`'s zero-flow pass: the frozen signature with each `zero_flow_form` that
        disagrees at `x` replaced (ADR 0064 D3), each counted in `flags`."""
        reported = list(self.frozen)
        for index, slot in enumerate(self.frozen):
            if slot.coordinate == ZERO_FLOW_FORM:  # ADR 0064 D3: dormancy agrees per trial
                form = self.problem.zero_flow_form(slot.subject, x)
                if form != slot.value:
                    self.flags[ZERO_FLOW_FORM] = self.flags.get(ZERO_FLOW_FORM, 0) + 1
                    reported[index] = replace(slot, value=form)
        return reported

    def _screen_slot(
        self,
        index: int,
        slot: Slot,
        x: npt.NDArray[np.float64],
        reported: list[Slot],
        refused: str | None,
    ) -> str | None:
        """`screen` at one `phase_set` slot: a flagged point's kernel set into `reported` (in
        place) where it moved, else its refusal; returns the first refusal so far."""
        if slot.coordinate != PHASE_SET:
            return refused
        inputs = self.problem.point_inputs(slot.subject, x)
        flag, failure, removed, indicators = self._screen_flag(slot, inputs)
        if flag is None:
            return refused
        self.flags[flag] = self.flags.get(flag, 0) + 1
        try:
            kernel = self.model.discover(slot.subject, inputs).signature
        except (DomainError, StatePointRefusedError) as error:
            return refused or failure or str(error)
        if kernel != slot.value:
            reported[index] = replace(slot, value=kernel)
            if flag == "indicator" and indicators is not None:  # ruling 1: the refused screen
                self.refused_at.setdefault(x.tobytes(), {}).update(
                    screen_values(slot.subject, indicators)
                )
            elif failure is not None:  # ruling 1: a slot the point removed, its amount
                self.refused_at.setdefault(x.tobytes(), {}).update(
                    {f"amount:{slot.subject}:{name}": value for name, value in removed}
                )
        elif failure is not None:
            refused = refused or failure
        return refused

    def _screen_flag(
        self, slot: Slot, inputs: tuple[float, ...]
    ) -> tuple[str | None, str | None, tuple[tuple[str, float], ...], Indicators | None]:
        """One slot's screen (ADR 0005 D3): its flag (`indicator`, `amount`, `refused` or
        `None`), the refusal's text, the slots a `SetChangedError` removed, and the indicators."""
        flag: str | None = None
        failure: str | None = None
        removed: tuple[tuple[str, float], ...] = ()
        indicators: Indicators | None = None
        try:
            evaluation = self.model.evaluate(slot.subject, inputs)
            indicators = self.model.indicators(slot.subject, inputs)
            self.note_screen(slot.subject, indicators)
            if indicators.flagged:
                flag = "indicator"
            elif len(cast(PhaseSet, slot.value)) > 1 and any(
                amount < 0.0 for amount in evaluation.amounts
            ):
                flag = "amount"
        except DomainError as error:
            flag, failure = "refused", str(error)
            if isinstance(error, SetChangedError):
                removed = error.removed
            self.note_root_absent(failure)
        return flag, failure, removed, indicators

    def kernel_signature(self, x: npt.NDArray[np.float64]) -> tuple[Signature, str | None]:
        """Each point's kernel set at `x` (the frozen value where the kernel cannot answer), and
        the first point that changed."""
        found = list(self.frozen)
        first: str | None = None
        for index, slot in enumerate(self.frozen):
            if slot.coordinate != PHASE_SET:
                continue
            try:
                kernel = self._kernel(slot.subject, x)
            except (DomainError, StatePointRefusedError):
                continue
            if kernel != slot.value:
                found[index] = replace(slot, value=kernel)
                first = first or slot.subject
        return tuple(found), first

    # -- PathOps ----------------------------------------------------------------------------------

    def converged(self, result: NewtonResult) -> Conversion | None:
        """Closure (ADR 0005 D4; module docstring): the zero-flow coordinate's agreement, each
        point's stability and amounts at the converged state, then the swapped-row test."""
        self.conflict = None
        moved = self._zero_flow_closure(result.x)
        if moved is not None:
            return moved
        reports: list[tuple[str, StabilityReport]] = []
        inadmissible: str | None = None
        for slot in self.frozen:  # F5-W2a3 R2: a native point's values become the flash at x*
            if slot.coordinate == PHASE_SET:
                self.model.settle(slot.subject, self.problem.point_inputs(slot.subject, result.x))
        for slot in self.frozen:
            if slot.coordinate != PHASE_SET:
                continue
            inputs = self.problem.point_inputs(slot.subject, result.x)
            report = self.model.stability(slot.subject, inputs)
            amounts = self.model.evaluate(slot.subject, inputs).amounts
            reports.append((slot.subject, report))
            if inadmissible is None and (
                report.witness is not None or any(amount < 0.0 for amount in amounts)
            ):
                inadmissible = slot.subject
        self.closure = tuple(reports)
        if inadmissible is not None:  # ruling 1: the closure's tm_min of the refused set
            tm_min = dict(reports)[inadmissible].tm_min
            self.closure_observed = {} if tm_min is None else {f"tm_min:{inadmissible}": tm_min}
        if inadmissible is None:
            moved = self._discrete_closure(result.x)
            if moved is not None:
                return moved
            self._swapped_row_test(result.x)
            return None
        signature, _ = self.kernel_signature(result.x)
        value = next(s for s in signature if s.subject == inadmissible).entry()[2]
        return Conversion(
            signature=self.remember(signature),
            opening=result.x,
            source="closure_projection",
            cause=f"inadmissible({inadmissible}, {value})",
        )

    def _zero_flow_closure(self, x: npt.NDArray[np.float64]) -> Conversion | None:
        """ADR 0064 D3's closure of `zero_flow_form`: agreement both ways at `x`; a difference
        restarts in the signature with every differing form flipped (adjacent: one step each)."""
        signature = list(self.frozen)
        first: Slot | None = None
        for index, slot in enumerate(self.frozen):
            if slot.coordinate != ZERO_FLOW_FORM:
                continue
            value = self.problem.zero_flow_form(slot.subject, x)
            if value != slot.value:
                signature[index] = replace(slot, value=value)
                first = first or signature[index]
        if first is None:
            return None
        return Conversion(
            signature=self.remember(tuple(signature)),
            opening=x,
            source="closure_projection",
            cause=f"kernel_disagrees({first.subject}, {first.value})",
        )

    def _discrete_closure(self, x: npt.NDArray[np.float64]) -> Conversion | None:
        """The closure of the coordinates an admissible `x` decides: the routings, then the
        controllers."""
        return self._routing_closure(x) or self._controller_closure(x)

    def _routing_closure(self, x: npt.NDArray[np.float64]) -> Conversion | None:
        """ADR 0065 D9's closure at an admissible `x`: the groups and the liquid order recomputed;
        the first routing that differs restarts in the adjacent assignment (`routing.toward`),
        cause `routing_order_changed(<unit>)`, every other coordinate as frozen."""
        for index, slot in enumerate(self.frozen):
            if slot.coordinate != PHASE_ROUTING:
                continue
            routed = self.problem.phase_routing(slot.subject, x)
            self.near_threshold[slot.subject] = routed.near_threshold
            frozen = cast(Assignment, slot.value)
            if routed.assignment == frozen:
                continue
            signature = list(self.frozen)
            signature[index] = replace(slot, value=toward(frozen, routed.assignment))
            return Conversion(
                signature=self.remember(tuple(signature)),
                opening=x,
                source="closure_projection",
                cause=f"routing_order_changed({slot.subject})",
            )
        return None

    def _controller_closure(self, x: npt.NDArray[np.float64]) -> Conversion | None:
        """ADR 0065 D10's closure (Q5.R9, module docstring): the first controller whose regime
        does not close at `x` restarts in the regime `controller.transition` opens, cause
        `controller_regime_changed(<instance>)` and clears the others' visited regimes; one into a
        joint regime opened before is `exhausted`. A closed regime's flag is its
        `near_threshold` entry."""
        for index, slot in enumerate(self.frozen):
            if slot.coordinate != CONTROLLER_REGIME:
                continue
            regime, visited = cast(str, slot.value), self.visited[slot.subject]
            reading = self.problem.controller_reading(slot.subject, x)
            following = controller.transition(regime, reading, visited)
            if following is None:
                flagged = controller.near_threshold(regime, reading)
                self.near_threshold[slot.subject] = (CONTROLLER_REGIME,) if flagged else ()
                continue
            signature = list(self.frozen)
            signature[index] = replace(slot, value=following)
            core = self.remember(tuple(signature))
            if controller.exhausted(_joint_regime(signature), self.joint):
                self.exhausted = core
            for subject, seen in self.visited.items():
                if subject != slot.subject:
                    seen.clear()
            return Conversion(
                signature=core,
                opening=x,
                source="closure_projection",
                cause=f"controller_regime_changed({slot.subject})",
            )
        return None

    def _swapped_row_test(self, x: npt.NDArray[np.float64]) -> None:
        """ADR 0012 D4 (c) at an admissible converged state: the first tested swapped row
        outside its tolerance is the conflict (module docstring)."""
        if not self.forms:
            return
        for row, value, tolerance in self.problem.swapped_rows(x):
            if not abs(value) <= tolerance:
                self.conflict = (row, value)
                return

    def blocked(self, result: NewtonResult) -> Conversion | None:
        """W3 rulings §8 (R1-4), the vanishing-slot conversion of a lifted `BOUND_BLOCKED`, read
        before `kernel_disagrees`: when every blocker is an amount of one slot L of one point P
        (through the problem's `phase_amounts`), P holds at least two slots, and the kernel at
        `result.x` agrees everywhere, the full blocked Newton step x̂ with every amount of L's
        outlet port set to `+0.0` restarts in the kernel's signature at x̂ if P's kernel there
        drops exactly L (one slot fewer, L's family removed from the frozen multiset), cause
        `vanishing_slot(<P>, <L>)`, observing each blocker's `amount:<P>:<L>` at `result.x` as
        `observations` does for a terminal block (W3 rulings §14.1 (b) v; read here, under the
        frozen set, because the record is written after the restart has reopened P: DECISION
        W3-R1-4-4). D5 item 2 (W3 review S1, rulings §15.4 "Conversion state"): on a problem with
        a `trial_map`, x̂ is built as a full trial is, the outlet zeroed first and then mapped with
        those positions as `landed`. Anything else is `None`; the restart gate is `decide`'s.
        The blockers are those of the exact direction: an id of `blocked_by` whose
        `blocked_direction` entry is `+0.0` is on R-064's Z* and is not one (W3 rulings §24.4,
        the amended §8 step 1; an exact comparison, no tolerance)."""
        amounts = getattr(self.problem, "phase_amounts", None)
        direction = result.blocked_direction
        blockers = self._exact_blockers(result)
        if not blockers or amounts is None or direction is None:
            return None
        leaving = self._leaving(result, amounts, blockers)
        if leaving is None:
            return None
        point, label, frozen, phase = leaving
        ids = self.problem.variable_ids
        outlet = self._outlet(amounts, result, ids, point, label)
        if outlet is None:
            return None
        x_hat = self._restart_point(result, direction, ids, outlet)
        if x_hat is None or not self._drops_only(point, x_hat, frozen, phase):
            return None
        signature, _ = self.kernel_signature(x_hat)
        observed = observed_direction(blockers, amounts, result.x)
        return Conversion(
            signature=self.remember(signature),
            opening=x_hat,
            source="closure_projection",
            cause=f"vanishing_slot({point}, {label})",
            observations=observed,
        )

    def _leaving(
        self, result: NewtonResult, amounts: Any, blockers: tuple[str, ...]
    ) -> tuple[str, str, PhaseSet, PhaseId] | None:
        """`blocked`'s steps 1 and 2 (W3 rulings §8): the one point P and slot L every blocker
        is an amount of, P's frozen set (two slots at least) and L's phase in it, when the
        kernel at `result.x` agrees everywhere; else `None`."""
        found = {(point, label) for vid in blockers for point, label, _ in amounts(vid, result.x)}
        if len(found) != 1 or any(len(amounts(vid, result.x)) != 1 for vid in blockers):
            return None
        ((point, label),) = found
        frozen = next(
            (
                cast(PhaseSet, s.value)
                for s in self.frozen
                if s.coordinate == PHASE_SET and s.subject == point
            ),
            None,
        )
        leaving = next((phase for phase in frozen or () if phase.render() == label), None)
        if frozen is None or len(frozen) < 2 or leaving is None:
            return None
        if self.kernel_signature(result.x)[1] is not None:  # step 2: `kernel_disagrees` acts
            return None
        return point, label, frozen, leaving

    def _outlet(
        self, amounts: Any, result: NewtonResult, ids: tuple[str, ...], point: str, label: str
    ) -> list[str] | None:
        """`blocked`'s step 3: the ids of the outlet port that routes L, and only L; `None` when
        a port routes L with another phase."""
        outlet: list[str] = []
        for vid in ids:  # step 3: the outlet port that routes L, and only L
            routed = {(p, phase) for p, phase, _ in amounts(vid, result.x)}
            if (point, label) in routed and len(routed) > 1:
                return None
            if routed == {(point, label)}:
                outlet.append(vid)
        return outlet

    def _restart_point(
        self,
        result: NewtonResult,
        direction: npt.NDArray[np.float64],
        ids: tuple[str, ...],
        outlet: list[str],
    ) -> npt.NDArray[np.float64] | None:
        """`blocked`'s x̂: the full blocked step with the outlet zeroed (then mapped as a full
        trial on a problem with a `trial_map`, D5 item 2); `None` below a lower bound."""
        x_hat = np.asarray(result.x, dtype=np.float64) + direction
        position = {vid: at for at, vid in enumerate(ids)}
        for vid in outlet:
            x_hat[position[vid]] = 0.0
        trial_map = getattr(self.problem, "trial_map", None)
        if trial_map is not None:  # D5 item 2 (W3 rulings §15.4, conversion state)
            x_hat = trial_map(
                np.asarray(result.x, dtype=np.float64),
                direction,
                1.0,
                x_hat,
                tuple(sorted(position[vid] for vid in outlet)),
            )
        zeroed = frozenset(outlet)
        if any(
            x_hat[position[vid]] < bound
            for vid, bound in self.problem.lower_bounds.items()
            if vid not in zeroed
        ):
            return None
        return x_hat

    def _drops_only(
        self, point: str, x_hat: npt.NDArray[np.float64], frozen: PhaseSet, leaving: PhaseId
    ) -> bool:
        """`blocked`'s step 4: P's kernel at x̂ drops exactly L (one slot fewer, L's family
        removed from the frozen multiset)."""
        try:  # step 4: P's kernel at x̂ drops exactly L
            kernel = self._kernel(point, x_hat)
        except (DomainError, StatePointRefusedError):
            return False
        expected = Counter(phase.family for phase in frozen)
        expected[leaving.family] -= 1
        if len(kernel) != len(frozen) - 1 or Counter(p.family for p in kernel) != +expected:
            return False
        return True

    def _exact_blockers(self, result: NewtonResult) -> tuple[str, ...]:
        """§8 step 1's B (W3 rulings §24.4): the ids of `result.blocked_by`, in its order, whose
        `result.blocked_direction` entry is `< 0.0`, the blockers of the exact direction; an id on
        R-064's Z* is `+0.0` there and is not one. An exact comparison, no tolerance; `()` when no
        direction is recorded."""
        direction = result.blocked_direction
        if direction is None:
            return ()
        position = {vid: at for at, vid in enumerate(self.problem.variable_ids)}
        return tuple(vid for vid in result.blocked_by if direction[position[vid]] < 0.0)

    def kernel_disagrees(self, result: NewtonResult) -> Conversion | None:
        signature, first = self.kernel_signature(result.x)
        if first is None:
            return None
        value = next(s for s in signature if s.subject == first).entry()[2]
        return Conversion(
            signature=self.remember(signature),
            opening=result.x,
            source="closure_projection",
            cause=f"kernel_disagrees({first}, {value})",
        )

    def at_candidate(self, candidate: Candidate, cause: str) -> Conversion:
        return Conversion(
            signature=candidate.signature,
            opening=candidate.x,
            source="phase_rejected_trial",
            cause=cause,
            trial=candidate,
        )

    def opening_check(self, conversion: Conversion) -> OpeningRefusal | None:
        """ADR 0005 D6 at the restart state: the kernel there must report the new signature for
        every point that changes (`active_set`), the state finite and inside its bounds."""
        target = self.signatures[conversion.signature]
        opening = cast(npt.NDArray[np.float64], conversion.opening)
        reported = list(target)
        for index, (slot, old) in enumerate(zip(target, self.frozen, strict=True)):
            if slot.coordinate == PHASE_SET and slot.value != old.value:
                try:
                    reported[index] = replace(slot, value=self._kernel(slot.subject, opening))
                except (DomainError, StatePointRefusedError):
                    return OpeningRefusal("active_set", slot.subject)
        return self._check(opening, conversion.signature, core_signature(tuple(reported)))

    def _check(
        self,
        x: npt.NDArray[np.float64],
        required: AttemptSignature,
        reported: AttemptSignature | None,
    ) -> OpeningRefusal | None:
        ids = self.problem.variable_ids
        state = OpeningState(
            {name: float(value) for name, value in zip(ids, x, strict=True)},
            _ONE_PROBLEM,
            _ONE_PROBLEM,
            reported=reported,
        )
        requirement = OpeningRequirement(
            required, _ONE_PROBLEM, _ONE_PROBLEM, ids, lower_bounds=self.problem.lower_bounds
        )
        return check_opening(state, requirement)

    # -- one attempt ------------------------------------------------------------------------------

    def scaled_norm(self, values: Sequence[float]) -> float:
        """‖S_F⁻¹ F‖_∞ of the residual `values`."""
        scaled = self.problem.scaling.scale_residual(values, self.problem.row_ids)
        return float(np.max(np.abs(scaled)))

    def attempt_problem(self, opening: npt.NDArray[np.float64]) -> Problem:
        """The attempt's own `Problem` (ADR 0005 D5): the screened residual, the Jacobian, and
        the compiled problem's trial map when it has one (W3 rulings §15.4)."""
        problem = self.problem
        frozen = core_signature(self.frozen)
        nan = tuple(math.nan for _ in problem.row_ids)

        def residual(x: npt.NDArray[np.float64]) -> Evaluation:
            at_opening = np.array_equal(x, opening)
            if not at_opening:  # D3: the opening state is not screened
                reported, refused = self.screen(x)
                if reported != self.frozen:
                    # a phase-rejected trial's values are never read (`newton._rejection`)
                    return Evaluation("ok", values=nan, signature=self.remember(reported))
                if refused is not None:
                    return Evaluation("out_of_domain", message=refused)
            try:
                values = tuple(float(value) for value in problem.residual(x))
            except DomainError as error:
                self.note_root_absent(str(error))
                return Evaluation("out_of_domain", message=str(error))
            if at_opening:
                self.opened_at[frozen] = self.scaled_norm(values)
            return Evaluation("ok", values=values, signature=frozen)

        def jacobian(x: npt.NDArray[np.float64]) -> sp.spmatrix | npt.NDArray[np.float64]:
            try:
                return problem.jacobian(x)
            except DomainError as error:
                raise JacobianUnavailableError("out_of_domain", str(error)) from error

        return Problem(
            variable_ids=problem.variable_ids,
            row_ids=problem.row_ids,
            residual=residual,
            jacobian=jacobian,
            scaling=problem.scaling,
            row_tolerance=problem.row_tolerance,
            lower_bounds=problem.lower_bounds,
            trial_map=getattr(problem, "trial_map", None),  # W3 rulings §15.4
            exact_columns=getattr(problem, "exact_columns", frozenset()),  # W3 rulings §22.5
        )


#: A prescribed opening (`solve`): a coordinate and its subject to the value it opens with.
type Opening = Mapping[tuple[str, str], PhaseSet | str | Assignment]


def _prescribed(run: _Run, slot: Slot, x: npt.NDArray[np.float64]) -> Slot:
    """`slot`'s value as `solve`'s `opening` gives it: a point opens at that set with no flash
    (`MaterialModel.open_at`); a routing, a form and a regime are read by `_open`'s own calls."""
    coordinate, subject, value = slot.coordinate, slot.subject, slot.value
    if coordinate == PHASE_SET:
        inputs = run.problem.point_inputs(subject, x)
        return replace(slot, value=run.model.open_at(subject, inputs, cast(PhaseSet, value)))
    admitted = {ZERO_FLOW_FORM: ZERO_FLOW_VALUES, CONTROLLER_REGIME: controller.REGIMES}
    if coordinate in admitted and value not in admitted[coordinate]:
        raise ValueError(f"{coordinate} {subject}: {value!r}")
    return slot


def _open(
    run: _Run, x: npt.NDArray[np.float64], opening: Opening | None = None
) -> tuple[Signature, npt.NDArray[np.float64]]:
    """ADR 0064 D4 at the initializer's state: each point's unrestricted flash; D-S4's
    `zero_flow_form` per instance; then D8's re-seed (`reopen`, ruling R1) before routing.
    Returns the signature and the opening state. Raises `ContractRefusedError`, `DomainError`.
    A coordinate in `opening` opens at the value given there (`solve`)."""
    problem = run.problem
    if opening is not None and not opening.keys() <= set(problem.coordinates):
        raise ValueError(f"opening: {sorted(opening)} are not all coordinates of the problem")
    slots: list[Slot] = []
    for coordinate, subject in problem.coordinates:
        if opening is not None and (coordinate, subject) in opening:
            slot = Slot(coordinate, subject, opening[coordinate, subject])
            slots.append(_prescribed(run, slot, x))
        elif coordinate == ZERO_FLOW_FORM:
            value = problem.zero_flow_form(subject, x)
            if value not in ZERO_FLOW_VALUES:
                raise ValueError(f"zero_flow_form {subject}: {value!r}")
            slots.append(Slot(coordinate, subject, value))
        elif coordinate == PHASE_SET:
            found = run.model.open(subject, problem.point_inputs(subject, x))
            slots.append(Slot(coordinate, subject, found.signature))
        elif coordinate == PHASE_ROUTING:
            slots.append(Slot(coordinate, subject, ""))  # routed below, its point opened
        elif coordinate == CONTROLLER_REGIME:
            slots.append(Slot(coordinate, subject, _OPENS))
        else:
            raise ValueError(f"no discrete coordinate {coordinate!r} in F5")
    x = _reseed(run, tuple(slots), x)
    # a prescribed routing is one that differs from the unrouted value: `_open_routing` keeps it
    unrouted = None if opening is None else tuple(replace(s, value="") for s in slots)
    signature = _open_routing(run, tuple(slots), x, unrouted)
    _open_forms(run, signature)
    _open_regimes(run, signature)
    return signature, x


def _present(signature: Signature) -> frozenset[str]:
    """The signature's `present` forms (`<instance>:<form>`)."""
    return frozenset(
        slot.subject
        for slot in signature
        if slot.coordinate == ZERO_FLOW_FORM and slot.value == "present"
    )


def _reseed(run: _Run, signature: Signature, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """Ruling R1: the problem's `reopen` at this opening, only when it has `zero_flow_form`
    coordinates (`x` itself otherwise)."""
    if not any(slot.coordinate == ZERO_FLOW_FORM for slot in signature):
        return x
    return run.problem.reopen(x, _present(signature))


def _open_routing(
    run: _Run, signature: Signature, x: npt.NDArray[np.float64], frozen: Signature | None
) -> Signature:
    """ADR 0065 D9 at an opening: a routing restart (its value differs from `frozen`'s) opens
    the conversion's assignment; every other opening routes at `x` (Q4.R13, the characters fixed
    with it). The problem is told each routing's assignment."""
    slots = list(signature)
    for index, slot in enumerate(signature):
        if slot.coordinate != PHASE_ROUTING:
            continue
        old = None if frozen is None else frozen[index]
        if old is None or slot.value == old.value:
            routed = run.problem.phase_routing(slot.subject, x)
            run.near_threshold[slot.subject] = routed.near_threshold
            slots[index] = replace(slot, value=routed.assignment)
        run.problem.open_routing(slot.subject, cast(Assignment, slots[index].value))
    return tuple(slots)


def _open_forms(run: _Run, signature: Signature) -> None:
    """ADR 0065 D7: the problem applies the swap of the signature's `present` forms; it is told
    only when that set changes."""
    present = _present(signature)
    if present != run.forms:
        run.problem.open_forms(present)
        run.forms = present


def _joint_regime(signature: Sequence[Slot]) -> tuple[str, ...]:
    """Every controller's regime in `signature`, in its order."""
    return tuple(cast(str, s.value) for s in signature if s.coordinate == CONTROLLER_REGIME)


def _open_regimes(run: _Run, signature: Signature) -> None:
    """ADR 0065 D10: each controller's regime and their joint one count as visited; the problem is
    told it only when it changes (the declared row is `tracking`'s). Called last at an opening,
    after every point that can refuse."""
    run.joint.add(_joint_regime(signature))
    for slot in signature:
        if slot.coordinate != CONTROLLER_REGIME:
            continue
        regime = cast(str, slot.value)
        run.visited.setdefault(slot.subject, set()).add(regime)
        if run.regimes.get(slot.subject, controller.TRACKING) != regime:
            run.problem.open_regime(slot.subject, regime)
            run.regimes[slot.subject] = regime


def _reopen(
    run: _Run, signature: Signature, x: npt.NDArray[np.float64]
) -> tuple[Signature, npt.NDArray[np.float64]]:
    """A restart's opening (F6-W4b3b ruling, steps 1 to 5): the points whose set changed, at the
    restart state; every `zero_flow_form` recomputed there (R3); D8's re-seed (`reopen`, R1);
    each point opened dormant at entry that no longer is, opened at the re-seeded state with the
    flash's set (default (iv)); then each routing (`_open_routing`). Returns the signature the
    attempt freezes and its opening state. D5 item 3 (W3-RV-1-F1): a `StatePointRefusedError`
    from either `model.open` leaves as `_OpenRefusedError`, naming the point."""
    model = run.model

    def opened(point: str, inputs: Sequence[float]) -> EquilibriumResult:
        try:
            return model.open(point, inputs)
        except StatePointRefusedError as error:
            raise _OpenRefusedError(error.coded, point) from error

    dormant = {
        slot.subject
        for slot in run.frozen
        if slot.coordinate == PHASE_SET and model.opened_dormant(slot.subject)
    }
    slots = list(signature)
    for slot, old in zip(signature, run.frozen, strict=True):
        if slot.coordinate == PHASE_SET and slot.value != old.value:
            found = opened(slot.subject, run.problem.point_inputs(slot.subject, x))
            if found.signature != slot.value:  # opening_check asked the same flash
                raise AssertionError(f"{slot.subject}: the restart flash moved")
    for index, slot in enumerate(signature):  # R3: zero_flow_form at every opening
        if slot.coordinate == ZERO_FLOW_FORM:
            slots[index] = replace(slot, value=run.problem.zero_flow_form(slot.subject, x))
    x = _reseed(run, tuple(slots), x)
    for index, (slot, old) in enumerate(zip(signature, run.frozen, strict=True)):
        if slot.subject in dormant and slot.coordinate == PHASE_SET and slot.value == old.value:
            # default (iv); a point still dormant opens dormant again (no flash, same set)
            inputs = run.problem.point_inputs(slot.subject, x)
            slots[index] = replace(slot, value=opened(slot.subject, inputs).signature)
    signature = _open_routing(run, tuple(slots), x, run.frozen)
    _open_forms(run, signature)
    _open_regimes(run, signature)
    return signature, x


def _attempt_record(
    run: _Run,
    attempt: int,
    source: str,
    trial: tuple[int, int, float] | None,
    x: npt.NDArray[np.float64],
    result: NewtonResult,
    decision: Decision,
    pattern: Any,
) -> AttemptRecord:
    """`solve`'s record of one attempt: its index, source and trial, its frozen signature,
    opening state digest, Newton outcome, decision, pattern, observations and notes."""
    return AttemptRecord(
        attempt,
        rendered(run.frozen),
        source,
        trial,
        state_sha256(x, run.problem.variable_ids),
        result.outcome,
        result.iterations,
        decision.kind,
        decision.cause,
        decision.message,
        pattern,
        observations=run.observations(result, decision),
        notes=tuple(run.notes),
    )


def _final(
    run: _Run,
    attempt: int,
    result: NewtonResult,
    decision: Decision,
    records: list[AttemptRecord],
    nearest: NearestResult | None,
) -> ContractResult:
    """`solve`'s result at a decision other than `restart`: the nearest result falls back to
    the attempt's accepted step (K03 §12.5's partial checkpoint)."""
    if nearest is None and result.accepted_any:  # K03 §12.5's partial checkpoint
        nearest = NearestResult(
            attempt, "accepted_step", result.x, rendered(run.frozen), result.residual_inf
        )
    return ContractResult(
        decision.outcome,
        result.x,
        rendered(run.frozen),
        tuple(records),
        run.closure,
        decision.message,
        result.counters,
        dict(run.flags),
        dict(run.near_threshold),
        nearest,
    )


def _saved(run: _Run) -> tuple[Any, dict[str, tuple[str, ...]], Any]:
    """What `_reopen` changes before it can refuse, at the frozen openings (W3-RV-1): each
    `phase_set` point's opening in the model (`MaterialModel.openings`; `None` for a model
    without it), the routings' near-threshold characters, and D8's `labelled` set the re-seed
    unmarks (a problem's own; `None` for one without it, DECISION W3-RV-1-1). The routings
    themselves are the frozen signature's values; the forms are applied last, after every point
    that can refuse."""
    openings = getattr(run.model, "openings", None)
    points = [slot.subject for slot in run.frozen if slot.coordinate == PHASE_SET]
    return (
        None if openings is None else openings(points),
        dict(run.near_threshold),
        getattr(run.problem, "labelled", None),
    )


def _restore(run: _Run, saved: tuple[Any, dict[str, tuple[str, ...]], Any]) -> None:
    """The frozen openings back after a refused `_reopen` (W3-RV-1): the points' (`_saved`),
    each routing told its frozen assignment again, the near-threshold characters, and the
    `labelled` set (marked again only when the re-seed changed it)."""
    openings, near_threshold, labelled = saved
    if openings is not None:
        run.model.restore_openings(openings)
    for slot in run.frozen:
        if slot.coordinate == PHASE_ROUTING:
            run.problem.open_routing(slot.subject, cast(Assignment, slot.value))
    run.near_threshold = near_threshold
    if labelled is not None and getattr(run.problem, "labelled", None) != labelled:
        run.problem.mark_labelled(labelled)  # type: ignore[attr-defined]


def _restart_opening(
    run: _Run, decision: Decision
) -> tuple[tuple[Signature, npt.NDArray[np.float64]] | None, Decision]:
    """A restart decision's opening (`_reopen`) at its conversion state, and the decision.
    W3-R1-2 (W3-round1-rulings §1 (b)): a point that refuses there (a material `DomainError`:
    its flash outside the box, a set it cannot hold) refuses the opening as `opening_check`'s
    `active_set` does (T03 §5.1): the decision becomes terminal `CHECKPOINT_INCOMPATIBLE`, never
    an exception out of the contract (DECISION W3-R1-2-2). W3-RV-1 (W3 review M1, D2-Q5): the
    refused opening is undone first (`_restore`), so that nothing after the terminal decision
    (its observations, the certificate, `state_points`) reads a point or a routing through it.
    D5 item 3 (W3-RV-1-F1): a `StatePointRefusedError` there (`model.open`'s degenerate point)
    is the restart's refusal alike, its point from `_OpenRefusedError.point` when present, else
    from the text (`_POINT`), else `opening`; the first opening (`_open` in `solve`) is
    unchanged."""
    conversion = decision.conversion
    assert conversion is not None
    if conversion.signature == run.exhausted:
        return None, _cycling(conversion)
    target = run.signatures[conversion.signature]
    saved = _saved(run)
    try:
        return _reopen(run, target, np.array(conversion.opening, dtype=np.float64)), decision
    except (DomainError, StatePointRefusedError) as error:
        _restore(run, saved)
        found = _POINT.match(str(error))
        point = getattr(error, "point", None) or (found["point"] if found else "opening")
        refused = OpeningRefusal("active_set", point)
        return None, Decision(
            "terminal",
            "CHECKPOINT_INCOMPATIBLE",
            f"checkpoint_incompatible({refused.detail})",
            cause=conversion.cause,
            conversion=conversion,
            observations=conversion.observations,
        )


def _recurrence(
    run: _Run, ended: Decision
) -> tuple[tuple[Signature, npt.NDArray[np.float64]] | None, Decision]:
    """F6-SAT ruling 1, item 4 (ADR 0064 Amendment 11): the opening `decide` ended as `ended`,
    when it returns with progress to a signature that differs from the frozen one in `phase_set`
    entries only, and its restart decision. Otherwise, a refused opening included, `None` and
    `ended` itself, with every opening as it was. `decide` has checked the attempt budget; the
    controllers' `exhausted` is tested first and still ends the solve."""
    conversion = ended.conversion
    if run.policy.cycle_rule != WITHOUT_PROGRESS or conversion is None:
        return None, ended
    target = run.signatures[conversion.signature]
    changed = {n.coordinate for n, o in zip(target, run.frozen, strict=True) if n != o}
    held = conversion.signature == run.exhausted or changed != {PHASE_SET}
    if held or run.opening_check(conversion) is not None:
        return None, ended
    message = restart_message(conversion)
    restart = replace(ended, kind="restart", outcome="PHASE_UPDATE_REQUIRED", message=message)
    saved = _saved(run)
    opened, _ = _restart_opening(run, restart)
    if opened is not None and _progressed(run, conversion.signature, opened[1]):
        return opened, restart
    if opened is not None:
        _restore(run, saved)
        _open_forms(run, run.frozen)
    return None, ended


def _progressed(run: _Run, signature: AttemptSignature, opening: npt.NDArray[np.float64]) -> bool:
    """Whether the scaled residual norm at the re-opened `opening` is at most θ times the norm at
    the last opening of `signature`; a residual the point refuses there is no progress."""
    limit = RECURRENCE_THETA * run.opened_at.get(signature, 0.0)
    with suppress(DomainError):
        return run.scaled_norm(run.problem.residual(opening)) <= limit
    return False


def _cycling(conversion: Conversion) -> Decision:
    """ADR 0005's cycle status, as `decide` words it, for a controller search that meets a
    joint regime this solve opened (`controller.exhausted`) in a signature not yet used."""
    return Decision(
        "terminal",
        "ACTIVE_SET_CYCLING",
        f"active_set_cycling({format_signature(conversion.signature)}; {conversion.cause})",
        cause=conversion.cause,
        conversion=conversion,
        observations=conversion.observations,
    )


def solve(
    problem: CompiledProblem,
    x0: Sequence[float] | npt.NDArray[np.float64],
    policy: SolvePolicy,
    *,
    trace: Trace,
    opening: Opening | None = None,
) -> ContractResult:
    """Run the attempt loop (module docstring) from the initializer's state `x0`. Raises
    `ContractRefusedError` for a policy other than v3 (ADR 0064 D3).

    `opening` (ADR 0066: the re-initialisation at an event) prescribes the values the first
    attempt opens with, by (coordinate, subject): a phase set at the point's last solved state
    (`MaterialModel.open_at`: no flash), a routing's assignment, a form, a regime. A coordinate it
    does not name opens as without it. Closure is unchanged, so an attempt whose prescribed value
    does not close restarts as any other. `None` is the steady solve."""
    refusal = v2_compiled_refusal(policy)
    if refusal is not None:
        raise ContractRefusedError(refusal)
    run = _Run(problem, policy)
    x = np.array([float(value) for value in x0], dtype=np.float64)
    counters = Counters()
    try:
        run.frozen, x = _open(run, x, opening)
    except DomainError as error:
        return ContractResult("EVALUATION_ERROR", x, (), (), (), f"opening: {error}", counters)
    refused = run._check(x, run.remember(run.frozen), None)
    if refused is not None:
        message = f"checkpoint_incompatible({refused.detail})"
        return ContractResult(
            "CHECKPOINT_INCOMPATIBLE", x, rendered(run.frozen), (), (), message, counters
        )
    used: list[AttemptSignature] = []
    records: list[AttemptRecord] = []
    source, trial = "initializer", None
    attempt = 0
    nearest: NearestResult | None = None  # ruling 1 (Q2): the last converged attempt's
    while True:
        run.begin()
        frozen = run.remember(run.frozen)
        used.append(frozen)
        wall = _Wall(policy, run)
        pattern = jacobian_pattern(problem.pattern(), problem.row_ids, problem.variable_ids)
        result = solve_newton(
            run.attempt_problem(x),
            x,
            policy,
            trace=trace,
            signature=frozen,
            attempt=attempt,
            counters=counters,
            observer=wall,
            opening=x,
        )
        counters = result.counters
        settle = getattr(problem, "settle", None)  # LINE07-X08 ruling 11: before closure reads x
        if result.converged and settle is not None:
            result = replace(result, x=settle(result.x))
        if result.converged:
            nearest = NearestResult(
                attempt, "converged_attempt", result.x, rendered(run.frozen), result.residual_inf
            )
        run.closure = ()
        decision = decide(
            result,
            attempt_index=attempt,
            frozen=frozen,
            wall=wall,
            ops=run,
            policy=policy,
            used=used,
        )
        if decision.kind == "converged" and run.conflict is not None:
            row, value = run.conflict
            decision = Decision(
                "terminal",
                "SPECIFICATION_CONFLICT",
                f"zero_flow_conflict({row})",
                observations={f"swapped_row:{row}": value},
            )
        opened: tuple[Signature, npt.NDArray[np.float64]] | None = None
        if decision.kind == "restart":
            opened, decision = _restart_opening(run, decision)
        elif decision.outcome == "ACTIVE_SET_CYCLING":
            opened, decision = _recurrence(run, decision)
        records.append(_attempt_record(run, attempt, source, trial, x, result, decision, pattern))
        if decision.kind != "restart":
            return _final(run, attempt, result, decision, records, nearest)
        conversion = decision.conversion
        assert conversion is not None and opened is not None
        run.frozen, x = opened
        source = conversion.source
        chosen = conversion.trial
        trial = None if chosen is None else (chosen.iteration, chosen.halving, chosen.alpha)
        attempt += 1
