"""`MaterialModel`, the thermo face (ADR 0063 D7; note §2.3.9), F4-WO4a.

`state_point(point_id, inputs, spec, methods, phases, outputs, formulation)` is the only path from
a unit to properties. A point is the amounts of one substream plus two specifications, each with
its quantity kind: TP (`T`, `P`), PH (`h` as `specific_enthalpy`, `molar_enthalpy` or
`enthalpy_flow`, with `P`), PS (`s` likewise, with `P`), PBETA (`beta`, the molar vapour fraction,
`dimensionless`, with `P`; a native method's `candidates: "method"` point only, W3 rulings §17.4:
served at β 0 and 1 on a `single` face and inside (0, 1) on a face with a VAPOR model, the other
cells refused typed before the flash; at a served edge the incipient phase adds its one-sided β
column to its family's rows, `_incipient_rows`; and a delegating pure fluid's, `saturated_beta`,
at every β ∈ [0, 1] as the saturated pair, F6GAP rulings §2: the empty family is evaluated at the
whole amount (E1) and its extensive contributions are +0.0 (E2)). The point is evaluated by the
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

**A native method's opened point** (F5-W2a2; ADR 0063 D7, ADR 0064 D1) is the phase service's
at any C: `open` and `discover` flash by `phase.flash.native_flash` (`flash_face`); the opened
point holds the face's slots (model, held root, amounts). `evaluate` at the opening's inputs reads
that answer as it stands (bitwise the flash's); at other inputs it solves the slots' fixed set
(`multiphase.solve_set`, from the opening's slots and T), and a slot that vanishes there is a
`DomainError` (the set changed). Outputs follow `material.point_eval`'s functions per slot on its
held root; their rows are the implicit-function theorem's on the converged augmented Jacobian
(`multiphase.implicit_rows`): dT/dĥ = 0 at π = C + 1. A per-phase output `<family>.<item>` is
the family's (`<family>` renders the first slot, ADR 0062 D6), +0.0 when it is not active
(DECISION F5-W2a2-3): with one slot of the family, that slot's own; with k ≥ 2 (a chain `FLUID`,
`FLUID.2`, ...), the pooled value over the k slots (LINE07-X08 round 2, ruling 1): sums from +0.0
in signature order, `<family>.n` = Σ n_k and `<family>.o` = (Σ n_k o_k) / Σ n_k, rows by the
quotient rule on the same sums. The channels (`phase_amounts`, `phase_enthalpies`) stay per slot.
The verifier's `open_claimed` (ADR 0081 D2) opens a point at a claimed state instead of a flash:
the claim's slots and T are the opening (`phase.flash.claimed_flash`), so `evaluate` at its
inputs reads the claim on the face and `discover` there returns the claim's answer.
`indicators` and `stability` are the face's tangent-plane test at the solved state
(`multiphase.test_set`, `phase.flash.native_report`). A delegating method's point opened at
more than one component with z > 0 is the same on its delegated face (`_face_provider`;
`phase.flash.delegated_flash`, F5-WO2b design note 5.4).

**Concurrency.** `_tracked` (a native point's tracked W_p, F5-W4b-2) is mutable per-run state on an
object a run reuses: sound single-threaded, not safe for concurrent solves on one material model.

**Exact cache per point** (D7): the last evaluation of each point, keyed on the composed
identity (method id, version, `implementation_sha256`, `data_sha256`, convention), the spec, the
inputs' IEEE-754 bit patterns and the phase set. Values and Jacobian at one state share it; any
other input is a fresh evaluation, so a declared-phase or delegated point's result is a pure
function of the key. A native opened point's is not established as one: away from its opening's
inputs (mid-attempt) the fixed-set solve starts from the opening's slots and T, so its last bits
depend on the opening. `settle` (F5-W2a3 ruling R2) makes the point's values at a converged state
the flash's there (the opening moves to it), a function of the inputs alone.

**Record entries read** (D7; ADR 0067 D6's F4 hook): `entries_read(point_id)` lists, for every
component in the supports of the point's active phases, every entry of its record the delegate
reads; a `file`- or `record`-admitted delegate reads its records whole (D2's admission), an
`identity` one reads none at a state (identity and formation are composition-time reads;
DECISION F4-WO4a-4).
"""

from __future__ import annotations

import math
import struct
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import wraps
from typing import TYPE_CHECKING, Any, Final, Literal, cast

import numpy as np
from numpy.typing import NDArray

from openflowsheet.canonical import normalize_zero
from openflowsheet.compile.spec import DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.opening import (
    best_trial,
    continued,
    labelled,
    restarted,
    seeded,
    set_change,
    without,
)
from openflowsheet.material.phase_id import PhaseSet
from openflowsheet.material.point_eval import (
    EvaluatingMethod,
    Partials,
    evaluate_state,
    extensive,
    one_phase_sensitivities,
    one_phase_temperature,
    output_partials,
    spec_target,
)
from openflowsheet.material.point_solve import PointSolveError
from openflowsheet.material.scales import EnergyScales
from openflowsheet.methods.delegated_face import DelegatedFace, DelegatedProvider, delegated_face
from openflowsheet.methods.isotherm import IsothermRefusedError
from openflowsheet.methods.native import ENTRIES_READ, NativeProvider
from openflowsheet.methods.phase_model import PhaseModelEvaluator
from openflowsheet.phase.fixed_set import solve_fixed_set
from openflowsheet.phase.flash import (
    beta_phase,
    claimed_flash,
    delegated_flash,
    flash,
    native_flash,
    native_report,
    native_target,
    reactive_flash,
    saturated_beta,
    saturated_pair,
)
from openflowsheet.phase.indicators import (
    Indicators,
    indicators,
    open_tracking,
    track,
    tracked_indicators,
)
from openflowsheet.phase.labels import candidates_of, label
from openflowsheet.phase.multiphase import (
    TAU_BETA,
    FaceFlash,
    Slot,
    carries,
    implicit_rows,
    solve_set,
    test_set,
)
from openflowsheet.phase.reactive import (
    ReactiveFace,
    conserved_basis_refusal,
    implicit_rows_at,
    reactive_point,
    solve_at,
)
from openflowsheet.phase.reuse import EXACT_REUSE, freeze, provider_face
from openflowsheet.phase.stability import stability
from openflowsheet.phase.types import (
    EquilibriumResult,
    FlashBasis,
    FlashError,
    FlashRefusedError,
    Incipient,
    ReactionRecord,
    StabilityReport,
)
from openflowsheet.reaction.structure import ReactingSystem
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider, Delegate
    from openflowsheet.methods.lock_view import DataLock
    from openflowsheet.methods.phase_model import PhaseModelValues
    from openflowsheet.phase.fixed_set import FixedSetSolution
    from openflowsheet.phase.multiphase import FaceRows, Form

__all__ = [
    "ClaimedSlot",
    "ClaimedState",
    "ClaimNotRenderedError",
    "Composition",
    "EntryRead",
    "MaterialModel",
    "Openings",
    "OutputRequest",
    "PhasePolicy",
    "PointEvaluation",
    "PointScales",
    "SetChangedError",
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
    "beta": frozenset({"dimensionless"}),
}
#: The pairs this work order solves: TP (no solve), PH and PS (T solved, π = 1); PBETA (β, P),
#: the molar vapour fraction, at a native method's `candidates: "method"` point (W3 rulings
#: §17.4).
SPECS: Final[Mapping[frozenset[str], str]] = {
    frozenset({"T", "P"}): "TP",
    frozenset({"h", "P"}): "PH",
    frozenset({"s", "P"}): "PS",
    frozenset({"beta", "P"}): "PBETA",
}
#: The foundation of the βP point's refusals (W3 rulings §17.4 item 2).
BETA_FOUNDATION: Final = "design-lane"
#: Mixture outputs and per-phase outputs (per-phase `h`, `s` are Ḣ/n, Ṡ/n on the convention).
MIXTURE_OUTPUTS: Final = ("T", "enthalpy_flow", "entropy_flow")
PHASE_OUTPUTS: Final = ("h", "s", "v", "Z", "cp", "n")
#: Q5.R7's label of every output of an opened point's inactive candidate other than its amount
#: `n`, and of every intensive output of a dormant point (sheet C4, ADR 0065 D6). A module
#: attribute so that Q5.A8's seam can set it at C > 1 (the handle's own label,
#: `units_v2.points.INACTIVE_LABEL`, serves a declared-phase point); production never assigns it.
INACTIVE_LABEL: float = 0.0
#: The outputs that are amounts or extensive flows: `+0.0` at an inactive slot or a dormant
#: point whatever the label (Q1.R4: Ḣ and every extensive attribute are exactly `+0.0`).
_EXTENSIVE: Final = frozenset({"enthalpy_flow", "entropy_flow"})


class LabelInputCounter:
    """ADR 0065 D8 (Q1.A9): the instrumented count of state-point evaluations with a label
    input (F6-W4b3b, DECISION F6-W4b3b-3). An input is a label when the problem names its
    position for the point (`MaterialModel.mark_label_inputs`, from the opening's form state,
    never from the value `+0.0`); a dormant point is not evaluated and is not counted. Every
    flash (`open`, `discover`, `settle`, `indicators`, `stability`) and every `evaluate` counts
    once. Tests read and reset `count`; production never reads it."""

    count: int = 0


#: The one counter (module-level: every `MaterialModel` adds to it).
LABEL_INPUTS: Final = LabelInputCounter()
#: The work order that builds what this one refuses.
DISCOVERY_FOUNDATION: Final = "F5-WO1"
FACE_FOUNDATION: Final = "F4-WO4"
#: The work order that opens a point with a conserved basis at a claim.
CONSERVED_FOUNDATION: Final = "X13-WO4"


class StatePointRefusedError(Exception):
    """A typed refusal of a state point at registration (`construct_unavailable`,
    `anchor_unavailable`)."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(coded.code)
        self.coded = coded


def _typed[**P, R](call: Callable[P, R]) -> Callable[P, R]:
    """`call` with an isotherm model's refusal (`IsothermRefusedError`, a slot evaluated outside
    its set's validity) re-raised as the point's typed refusal, as `_flash` re-raises the flash's
    (`multiphase.flash_face`'s `_typed`, review M1; DECISION PRISMA-FIX2-1). It wraps the methods
    that reach the face outside a flash (`solve_set`, `implicit_rows`, `test_set`, `face.evaluate`,
    `point_eval`'s provider calls), never a caller of `_flash` (whose caller frame PERF's counts
    record)."""

    @wraps(call)
    def typed(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return call(*args, **kwargs)
        except IsothermRefusedError as refused:
            raise StatePointRefusedError(Coded(refused.code, refused.params)) from refused

    return typed


class SetChangedError(DomainError):
    """A `DomainError` raised when a point's solve removed slots of its phase set (`(the set
    changed)`): `removed` holds each vanished slot's label and amount fraction, as its text
    renders them (X08-WO6: the phase contract's screen reads these, not the text)."""

    def __init__(self, message: str, removed: tuple[tuple[str, float], ...] = ()) -> None:
        super().__init__(message)
        self.removed = removed


@dataclass(frozen=True, slots=True)
class StateInputs:
    """The variable ids feeding a point: the amounts of each inlet connection in the substream's
    carried order, then the two specification values in `spec` order. Only a point with a
    conserved basis takes more than one inlet (ADR 0082 D1): it forms their sum itself."""

    inlets: tuple[tuple[str, ...], ...]
    spec: tuple[str, str]

    @property
    def amounts(self) -> tuple[str, ...]:
        """Every inlet's amounts, one inlet after the other: the order of a point's inputs."""
        return tuple(name for inlet in self.inlets for name in inlet)

    @property
    def names(self) -> tuple[str, ...]:
        """The inputs' own names: `n[<i>]`, and `n[<inlet>][<i>]` at more than one inlet."""
        if len(self.inlets) == 1:
            return tuple(f"n[{i}]" for i in range(len(self.inlets[0])))
        return tuple(
            f"n[{k}][{i}]" for k, inlet in enumerate(self.inlets) for i in range(len(inlet))
        )


@dataclass(frozen=True, slots=True)
class PhasePolicy:
    """Candidate phases and the mode (note §2.3.9): one candidate, `fixed` (SL-08), or the
    method's candidates, `"method"`, `equilibrium` (SL-10: discovered at openings by
    `phase.flash`, ADR 0064 D4)."""

    candidates: tuple[str, ...] | Literal["method"]
    mode: Literal["equilibrium", "fixed", "frozen_from_inlet"] = "fixed"


@dataclass(frozen=True, slots=True)
class OutputRequest:
    per_phase: tuple[str, ...] = ()
    mixture: tuple[str, ...] = ()
    #: Whether evaluations fill `PointEvaluation.phase_volumes` (a `candidates: "method"` point
    #: only): an internal channel, no output.
    volumes: bool = False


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


def composition_key(substream: str, method_set: str | None) -> str:
    """A composition's key in its model (F4-BND D3): `<substream>@<method-set digest>`, or the
    bare substream id for a composition built without a digest."""
    return substream if method_set is None else f"{substream}@{method_set}"


@dataclass(frozen=True, slots=True)
class Composition:
    """One substream's composed method under one method set; `method_set` the set's digest
    (`implementation_sha256` of its method, DECISION S3-5), `None` for a model of one set."""

    substream: str
    method: str
    version: str
    provider: ComposedProvider | NativeProvider
    method_set: str | None = None

    @property
    def key(self) -> str:
        return composition_key(self.substream, self.method_set)


@dataclass(frozen=True, slots=True)
class PointScales:
    """A point's D6 scales: its spec row's scale and the ĥ step bound per K of T step bound."""

    row: float
    enthalpy_step_per_kelvin: float


@dataclass(frozen=True, slots=True)
class Openings:
    """`MaterialModel.openings`: some points' opening state, for `restore_openings` (W3-RV-1).
    Per point: (point, signature, opened dormant, face, solved state, tracked W_p, cache entry,
    claim), `None` for an entry the point does not hold."""

    saved: tuple[tuple[str, Any, bool, Any, Any, Any, Any, Any], ...]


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
    #: An opened point's active phases' total amounts in signature order (the screen's
    #: disappearance test, `phase/contract.py`); empty for a declared-phase point.
    amounts: tuple[float, ...] = ()
    #: A native opened point's slots' held roots in signature order (the held root, read on its
    #: branch by `held_root`, the verifier's root identity at a `single` method, DECISION
    #: F5-W2c-1); empty otherwise.
    roots: tuple[int, ...] = ()
    #: An opened point's active phases' per-component amounts n_p,i in signature order, every
    #: slot (not only a chain's head); empty for a declared-phase point. The framework's routed
    #: outlet rows read them (ADR 0065 D9; DECISION F6-W4b2b-2): an internal channel, no output
    #: name. Out of the repr and the comparison.
    phase_amounts: tuple[tuple[float, ...], ...] = field(default=(), repr=False, compare=False)
    #: d n_p,i / d(inputs): per slot, per component, a row over the inputs (`jacobian`'s columns).
    phase_amount_rows: tuple[tuple[tuple[float, ...], ...], ...] = field(
        default=(), repr=False, compare=False
    )
    #: An opened point's active phases' molar enthalpies h_p (J/mol, the quantity `<label>.h`
    #: carries) in signature order, every slot; filled wherever `phase_amounts` is. Routed reads
    #: take h by slot from it, never by output name (LINE07-X08 ruling 5). Out of the repr and
    #: the comparison.
    phase_enthalpies: tuple[float, ...] = field(default=(), repr=False, compare=False)
    #: d h_p / d(inputs): per slot, a row over the inputs (`phase_amount_rows`' layout).
    phase_enthalpy_rows: tuple[tuple[float, ...], ...] = field(
        default=(), repr=False, compare=False
    )
    #: A point registered with `volumes` (one over a volume's contents): its active phases' molar
    #: volumes v_p (m3/mol, the quantity `<label>.v` carries) in signature order, every slot; empty
    #: at any other point. Out of the repr and the comparison.
    phase_volumes: tuple[float, ...] = field(default=(), repr=False, compare=False)
    #: d v_p / d(inputs): per slot, a row over the inputs (`phase_amount_rows`' layout).
    phase_volume_rows: tuple[tuple[float, ...], ...] = field(default=(), repr=False, compare=False)
    #: An opened point's active slots' phase models in signature order (a face slot's model, a
    #: faceless point's family; ADR 0081 D1's claim reads them); empty where `phase_amounts` is.
    #: Out of the repr and the comparison.
    phase_models: tuple[str, ...] = field(default=(), repr=False, compare=False)
    #: With `MaterialModel.entering`: the positions of the inputs whose column is not the
    #: derivative (amounts at zero; `docs/derivations/F7-absent.md` section 2). Empty: every column
    #: is, or the switch is off. Out of the repr and the comparison.
    no_derivative: tuple[int, ...] = field(default=(), repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class ClaimedSlot:
    """ADR 0081 D1: one claimed slot, by value: its phase model, its held root (a face's root
    index; the face's own index under `split`, `None` for a faceless point) and its component
    amounts in the method's order."""

    model: str
    root: int | None
    n: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class ClaimedState:
    """ADR 0081 D1: a point's claimed state, the answer under test (never a cache): the
    signature labels in order, T, P and the slots in signature order. It carries no output,
    residual, derivative or iteration count."""

    signature: tuple[str, ...]
    temperature: float
    pressure: float
    slots: tuple[ClaimedSlot, ...]


class ClaimNotRenderedError(DomainError):
    """ADR 0081 D1.1 cause 7 (`label`): the method's rendering of the claimed slots (Q4.R3's
    order, Q4.R6's families) is not the claim's signature, slot for slot."""


#: One channel's values and rows by slot, as an evaluation fills them.
type _Channel = list[tuple[float, tuple[float, ...]]]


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
    #: A `candidates: "method"` point's candidate families in canonical order; else empty.
    candidates: tuple[str, ...] = ()
    #: An X-form specification's XP point (sheet C3): the refusal its opening raises where its
    #: (X, P) does not fix the state (`specification_degenerate`, `_degenerate`); else `None`.
    degenerate: Coded | None = None
    #: Whether its evaluations fill `phase_volumes` (F7: a point over a volume's contents).
    volumes: bool = False
    #: The conserved rows of a point at chemical equilibrium (ADR 0082 D1); else `None`.
    reacting: ReactingSystem | None = None

    @property
    def count(self) -> int:
        """The amounts among its inputs, every inlet's: the two spec values follow them."""
        return len(self.inputs.inlets) * len(self.masses)

    @property
    def basis(self) -> FlashBasis:
        return FlashBasis(self.masses, self.reacting)

    @property
    def channels(self) -> tuple[str, ...]:
        """The items read by slot beside the outputs (`phase_enthalpies`, `phase_volumes`)."""
        return ("h", "v") if self.volumes else ("h",)

    def no_channels(self) -> dict[str, _Channel]:
        """The channels before a slot is read."""
        return {item: [] for item in self.channels}

    def slot_reads(
        self, family: str, channels: Mapping[str, _Channel]
    ) -> tuple[tuple[str, _Channel | None], ...]:
        """What one slot of `family` is read for: its channels first (ruling 5: `<family>.h`'s own
        partials, and `.v`'s), each with the list it fills, then the outputs (`None`)."""
        own = tuple((f"{family}.{item}", channels[item]) for item in self.channels)
        return (*own, *((output, None) for output in self.outputs))


@dataclass(frozen=True, slots=True)
class _FaceRead:
    """`_evaluate_face`'s solved state that each slot's outputs read (built once per call): the
    rows' column `order` (amounts, then the spec with P's column), dT/dθ in it as `d_t`, P's
    column `is_p`, the row width and the slot count by family."""

    provider: NativeProvider | DelegatedProvider
    point: _Point
    t: float
    pressure: float
    rows: FaceRows
    order: list[int]
    d_t: list[float]
    is_p: int
    width: int
    members: Counter[str]
    #: With `MaterialModel.entering` the components at zero amount, else empty.
    absent: tuple[int, ...] = ()


@dataclass(slots=True)
class _FaceAcc:
    """`_evaluate_face`'s outputs as its slots fill them: named outputs' values and rows, mixture
    sums, a family of k >= 2 slots' member partials (`<family>.<item>`, pooled after the slots),
    each slot's amounts and amount rows and, by item, its channels (`_Point.channels`)."""

    values: dict[str, tuple[float, tuple[float, ...]]]
    sums: dict[str, list[float]]
    pooled: dict[str, dict[str, list[tuple[float, tuple[float, ...]]]]]
    phase_amounts: list[tuple[float, ...]]
    phase_rows: list[tuple[tuple[float, ...], ...]]
    channels: dict[str, _Channel]


@dataclass(frozen=True, slots=True)
class _TwoPhase:
    """`_evaluate_two_phase`'s solved state that each family's outputs read (built once per
    call), and the call's own output containers, filled in place."""

    provider: ComposedProvider | NativeProvider
    point: _Point
    solution: FixedSetSolution
    index: int
    is_p: tuple[bool, ...]
    width: int
    values: dict[str, tuple[float, tuple[float, ...]]]
    sums: dict[str, list[float]]
    channels: dict[str, _Channel]


@dataclass(frozen=True, slots=True)
class _Native:
    """`_evaluate_native`'s points and their reads that its steps share (built once per call):
    amounts by point, spec values by name, P, the method's T box, and the T iterates and step
    counts, written in place by `_native_temperatures`."""

    provider: NativeProvider
    points: tuple[_Point, ...]
    phase: str
    n: NDArray[np.float64]
    specs: list[dict[str, float]]
    pressure: NDArray[np.float64]
    box: tuple[float, float]
    temperature: NDArray[np.float64]
    iterations: NDArray[np.int_]


def _bits(values: Sequence[float]) -> bytes:
    return struct.pack(f"<{len(values)}d", *values)


def _sum(values: Sequence[float]) -> float:
    total = 0.0
    for value in values:
        total += value
    return total


class MaterialModel:
    """The thermo face of one compiled problem: its points, blocks and caches."""

    def __init__(
        self, lock: DataLock, compositions: Sequence[Composition], scales: EnergyScales
    ) -> None:
        self._lock = lock
        self._compositions: dict[str, Composition] = {}
        for composition in compositions:
            if composition.key in self._compositions:
                raise ValueError(f"composition {composition.key!r} is given twice")
            self._compositions[composition.key] = composition
        self._scales = scales
        #: Whether an opened point's column of a component at zero amount is its one-sided
        #: derivative (F7; `docs/derivations/F7-absent.md` section 2). `compile_units` sets it for a
        #: problem with a dynamic unit, before any point; no steady problem does.
        self.entering = False
        self._points: dict[str, _Point] = {}
        self._cache: dict[str, tuple[tuple[Any, ...], PointEvaluation]] = {}
        self._signatures: dict[str, tuple[str, ...]] = {}
        #: The points whose last opening found them dormant (sheet C4; `opened_dormant`).
        self._opened_dormant: set[str] = set()
        #: A native method's opened point: the opening's input bits and the face's answer.
        self._faces: dict[str, tuple[bytes, FaceFlash]] = {}
        #: A native opened point's last solved state: input bits, slots, T, ln-f residual.
        self._solved: dict[str, tuple[bytes, tuple[Slot, ...], float, float]] = {}
        #: ADR 0064 D5 at C > 1: a native opened point's tracked W_p (Q5.R8), set at its opening
        #: and continued at each later screen or closure (path-dependent by Q5.R8's wording).
        self._tracked: dict[str, tuple[Incipient, ...]] = {}
        #: D8's label inputs by point: the input positions holding a label (`mark_label_inputs`).
        self._label_inputs: dict[str, frozenset[int]] = {}
        #: A delegating composition's delegated face by composition key (`_face_provider`), `None`
        #: where the method has none.
        self._delegated: dict[str, DelegatedProvider | None] = {}
        #: PERF P1-1: a native point's last successful flash, kept by the point object and the
        #: inputs' exact bits (`_flash`; `phase.reuse`); one entry per point, frozen (I6).
        self._native: dict[str, tuple[_Point, bytes, tuple[EquilibriumResult, FaceFlash]]] = {}
        #: ADR 0081 D2: a point opened at a claim (`open_claimed`): the inputs' bits and the
        #: claim's answer, which `discover` returns at those bits instead of a flash.
        self._claimed: dict[str, tuple[bytes, EquilibriumResult]] = {}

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
        degenerate: Coded | None = None,
        reacting: ReactingSystem | None = None,
    ) -> StatePointSymbols:
        """Register a point; its outputs' compiled ids. Raises `StatePointRefusedError`
        (`construct_unavailable`) for what SL-08 does not build, `ValueError` for a malformed
        request. `degenerate` (a `candidates: "method"` TP point only: an X-form specification's
        XP point, sheet C3) is the refusal `open` raises where (T, P) does not fix the state.
        `reacting` (a `candidates: "method"` point only) puts the point at chemical equilibrium
        over that system's conserved rows (ADR 0082 D1; `phase/reactive.py`)."""
        if point_id in self._points:
            raise ValueError(f"state point {point_id!r} is registered twice")
        composition = self.composition(methods)
        provider = composition.provider
        components = provider.describe().components
        form, names = _point_form(
            point_id, inputs, components, spec, formulation, reacting is not None
        )
        description = provider.describe_method()
        phase_models = {model.phase for model in description.phase_models}
        discovered = phases.candidates == "method"
        if form == "PBETA":
            _beta_admitted(provider, discovered, names)
        if reacting is not None:
            _reacting_admitted(point_id, provider, spec, composition.method, discovered)
        families = _point_families(point_id, composition, phases, discovered, phase_models)
        phase = "" if discovered else families[0]
        requested = _point_outputs(point_id, outputs, families)
        if outputs.volumes and not discovered:
            raise ValueError(f'{point_id}: volumes by slot take a candidates "method" point')
        read = (*requested, f"{families[0]}.v") if outputs.volumes else requested
        self._outputs_admitted(composition, form, read, families, components)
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
            (identity, spec, ("method", *families) if discovered else (phase,)),
            families if discovered else (),
            degenerate,
            outputs.volumes,
            reacting,
        )
        if degenerate is not None and (form != "TP" or not discovered):
            raise ValueError(f'{point_id}: a degeneracy check takes a candidates "method" TP point')
        self._points[point_id] = point
        block = self._block_id(composition)
        return StatePointSymbols(block, {name: f"{block}.{point_id}.{name}" for name in requested})

    def composition(self, methods: str) -> Composition:
        """The composition `methods` names (F4-BND §4.3): the one keyed `methods`, else the only
        composition on the substream `methods` (or its part before `@`) names. Raises
        `ValueError` where that substream has none or several (a stale bare key in a run of two
        method sets)."""
        found = self._compositions.get(methods)
        if found is not None:
            return found
        substream = methods.partition("@")[0]
        on = [c for c in self._compositions.values() if c.substream == substream]
        if len(on) != 1:
            raise ValueError(
                f"no single composition for {methods!r}: {len(on)} on substream {substream!r}"
            )
        return on[0]

    def point_composition(self, point_id: str) -> Composition:
        """The composition the registered point `point_id` is evaluated by."""
        return self._points[point_id].composition

    def detached(self) -> MaterialModel:
        """A model over this one's lock, compositions and scales, with no point: where the
        framework registers a point that is no part of the compiled problem (ADR 0065 D8's
        Q1.R6 (2) seed, F6-W4b3d). It shares the providers and nothing else: no block, cache,
        opening or label marking of this model sees its points."""
        found = MaterialModel(self._lock, tuple(self._compositions.values()), self._scales)
        found.entering = self.entering
        return found

    def _outputs_admitted(
        self,
        composition: Composition,
        form: str,
        requested: tuple[str, ...],
        families: tuple[str, ...],
        components: tuple[str, ...],
    ) -> None:
        """`state_point`'s property checks: every item the requested outputs read (and `s` at
        PS) is one the method provides; an entropy read is admitted (`_entropy_admitted`)."""
        provided = composition.provider.describe().properties
        items = set().union(*(_items(requested, family) for family in families))
        for item in sorted(items | ({"s"} if form == "PS" else set())):
            if item not in provided:
                raise _refusal(f"property:{item}:{composition.method}", FACE_FOUNDATION)
        if form == "PS" or "s" in items:
            self._entropy_admitted(composition, components)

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

    def components(self, methods: str) -> tuple[tuple[str, Mapping[str, Any]], ...]:
        """The components of `methods`' substream with their records, in the method's order."""
        locked = self._lock.components(self.composition(methods).substream)
        return tuple((component, self._lock.record(sha)) for component, sha in locked)

    def _block_id(self, composition: Composition) -> str:
        return f"statepoints{list(self._compositions).index(composition.key)}"

    # -- blocks ---------------------------------------------------------------------------------

    def blocks(self) -> tuple[MethodBlock, ...]:
        """One block per composed method with at least one point, in composition order."""
        found = []
        for composition in self._compositions.values():
            points = tuple(p for p in self._points.values() if p.composition is composition)
            if points:
                found.append(MethodBlock(self, self._block_id(composition), points))
        return tuple(found)

    def block_inputs(self) -> dict[str, tuple[str, ...]]:
        """`ProblemSpec.block_inputs` of `blocks()`: each block's feeding variable ids."""
        return {
            block.block_id: tuple(
                name for p in block.points for name in (*p.inputs.amounts, *p.inputs.spec)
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
            "PBETA": 1.0,  # the β row is scaled by the amount (`_evaluate_face`; Q-S1-3)
        }[form]
        return PointScales(row, self._scales.capacity_ref)

    def evaluate(self, point_id: str, inputs: Sequence[float]) -> PointEvaluation:
        """The point at `inputs` (its amounts, then its two spec values), through the exact
        cache. Raises `DomainError` when the method or the solve refuses."""
        point = self._points[point_id]
        signature = self._signatures.get(point_id)
        if point.candidates and signature is None:
            raise DomainError(f'{point_id}: not opened (a candidates "method" point opens first)')
        if _dormant(inputs, point.count):
            dormant = _dormant_evaluation(point, len(inputs))
            if self.entering:
                return replace(dormant, no_derivative=tuple(range(point.count)))
            return dormant
        self._count_label_input(point_id)
        key = (
            (*point.key_prefix, _bits(inputs))
            if signature is None
            else (*point.key_prefix, signature, _bits(inputs))
        )
        cached = self._cache.get(point_id)
        if cached is not None and cached[0] == key:
            return cached[1]
        evaluation = (
            self._evaluate(point, tuple(inputs))
            if signature is None
            else self._evaluate_open(point, signature, tuple(inputs))
        )
        evaluation = self._named(point, inputs, evaluation)
        self._cache[point_id] = (key, evaluation)
        return evaluation

    def _named(
        self, point: _Point, inputs: Sequence[float], found: PointEvaluation
    ) -> PointEvaluation:
        """With `entering`, `found` of a point without a face solution and its `no_derivative`: the
        components at zero amount that its one phase does not hold, or all of them in two phases,
        whose columns become +0.0; and all of them where the entropy enters (`_entropic`), whose
        columns stay. `_evaluate_face` answers for its own points; without `entering`, `found`."""
        if not self.entering:
            return found
        absent = tuple(c for c in range(len(point.masses)) if not inputs[c] > 0.0)
        if not absent or point.point_id in self._faces:
            return found
        without = absent
        if len(found.amounts) != 2:
            provider = self._face_provider(point)
            (family,) = self._signatures.get(point.point_id) or (point.phase,)
            held = None if provider is None else carries(provider.face, family)
            without = tuple(c for c in absent if held is not None and not held[c])
        return replace(
            _without_columns(found, without), no_derivative=absent if _entropic(point) else without
        )

    # -- openings (ADR 0064 D4) -------------------------------------------------------------------

    def open(self, point_id: str, inputs: Sequence[float]) -> EquilibriumResult:
        """D4: the unrestricted flash (`phase.flash`) of a `candidates: "method"` point at
        `inputs`; its signature is the point's active set until the next opening. Raises
        `DomainError` when the flash cannot be evaluated there, `StatePointRefusedError` for a
        construct it does not build (`flash:multicomponent`). A dormant point (sheet C4) opens
        with the empty signature, every candidate inactive, and no flash (DECISION F6-W4b3a-2)."""
        result, face = self._flash(point_id, inputs)
        refusal = self._points[point_id].degenerate
        if refusal is not None and _degenerate(result, inputs, self._points[point_id].count):
            raise StatePointRefusedError(refusal)
        if result.records == _DORMANT_RECORDS:
            self._faces.pop(point_id, None)
            self._opened_dormant.add(point_id)
        else:
            self._opened_dormant.discard(point_id)
        # each active phase's rendering: its family for a chain's first slot (ADR 0062 D6)
        self._signatures[point_id] = tuple(phase.render() for phase in result.signature)
        self._claimed.pop(point_id, None)
        self._cache.pop(point_id, None)
        self._solved.pop(point_id, None)
        self._tracked.pop(point_id, None)
        # a delegating point reopened at one component leaves its face (DECISION F5-WO2b-3a-1)
        self._faces.pop(point_id, None)
        if face is not None:
            self._faces[point_id] = (_bits(inputs), face)
            point = self._points[point_id]
            provider = self._face_provider(point)
            assert provider is not None
            if _present(point, inputs) > 1:  # C > 1
                self._tracked[point_id] = open_tracking(
                    provider.face, face.slots, face.temperature, face.pressure, face.stability
                )
        return result

    def settle(self, point_id: str, inputs: Sequence[float]) -> EquilibriumResult | None:
        """F5-W2a3 ruling R2: a native opened point's flash at `inputs`, exactly as `open` runs
        it (cold, forward trials, the point's T box). When its rendering equals the point's
        signature it becomes the point's face at `inputs` (the opening is unchanged), so the
        values there are the flash's: a function of the inputs alone. A disagreeing or failed
        flash changes nothing (check (2) reports it). `None` for any other point, else the
        flash's result."""
        if point_id not in self._faces:
            return None
        try:
            result, face = self._flash(point_id, inputs)
        except DomainError:
            return None
        except StatePointRefusedError:
            if self._points[point_id].reacting is None:
                raise
            return None
        if face is not None and (
            tuple(phase.render() for phase in result.signature) == self._signatures[point_id]
        ):
            self._faces[point_id] = (_bits(inputs), face)
            self._cache.pop(point_id, None)
            self._solved.pop(point_id, None)
        return result

    def discover(self, point_id: str, inputs: Sequence[float]) -> EquilibriumResult:
        """`open`'s flash without the opening: the kernel's answer at `inputs` (ADR 0005 D3's
        "ask the kernel"); the point's signature is unchanged. Raises as `open`. At the inputs
        of an opening at a claim (`open_claimed`) it is the claim's answer, no flash (ADR 0081
        D2)."""
        claimed = self._claimed.get(point_id)
        if claimed is not None and claimed[0] == _bits(inputs):
            return claimed[1]
        return self._flash(point_id, inputs)[0]

    def openings(self, point_ids: Sequence[str]) -> Openings:
        """W3-RV-1 (W3 review M1, D2-Q5): the points' opening state as `open` leaves it (the set,
        whether dormant, the face, the solved state, the tracked W_p, the cache entry and the
        claim (`open_claimed`, ADR 0081 D2; DECISION W3-MM-2)), so that `restore_openings` can undo
        the openings that follow."""
        return Openings(
            tuple(
                (
                    pid,
                    self._signatures.get(pid),
                    pid in self._opened_dormant,
                    self._faces.get(pid),
                    self._solved.get(pid),
                    self._tracked.get(pid),
                    self._cache.get(pid),
                    self._claimed.get(pid),
                )
                for pid in point_ids
            )
        )

    def restore_openings(self, openings: Openings) -> None:
        """Each point of `openings` back to its saved state, as if no `open` had run since: a
        refused restart's partial reopen undone (W3-RV-1)."""
        for pid, signature, dormant, face, solved, tracked, cached, claimed in openings.saved:
            _put(self._signatures, pid, signature)
            _put(self._faces, pid, face)
            _put(self._solved, pid, solved)
            _put(self._tracked, pid, tracked)
            _put(self._cache, pid, cached)
            _put(self._claimed, pid, claimed)
            if dormant:
                self._opened_dormant.add(pid)
            else:
                self._opened_dormant.discard(pid)

    def open_claimed(
        self, point_id: str, inputs: Sequence[float], claim: ClaimedState
    ) -> EquilibriumResult | None:
        """ADR 0081 D2: open a `candidates: "method"` point at the claimed state `claim` (bound
        to `inputs` by the caller, D1.1), with no unrestricted flash, no bracketed search, no
        TP flash and no Newton step. On a face (`_face_provider`; a delegating method at more
        than one component) the opening's slots and T are the claim's (`phase.flash.
        claimed_flash`), so `evaluate` at `inputs` reads the claim on the face (the `_bits(
        inputs) == opened` branch of `_evaluate_face`) and `discover` there returns this
        answer. A faceless point's signature is the claim's, its evaluation the method's at
        that signature (`_evaluate_open`), and the result `None`. Raises
        `ClaimNotRenderedError` (nothing opened) when the method's rendering of the claimed
        slots differs from the claim's signature, `DomainError` where a claimed root is
        absent, and `open`'s `StatePointRefusedError` (sheet C3, `_degenerate`; nothing opened)
        at an XP point of one component whose claim the flash's scalar test finds exactly as
        stable as an inactive candidate (STAB1 review should-fix 3). A point with a conserved
        basis is refused: a claim holds no reaction state."""
        point = self._points[point_id]
        if not point.candidates:
            raise ValueError(f'{point_id} declares its phase; only candidates "method" open')
        if point.reacting is not None:
            raise _refusal("claimed_state:conserved_basis", CONSERVED_FOUNDATION)
        self._count_label_input(point_id)
        count = len(point.masses)
        provider = self._face_provider(point)
        faced = provider is not None and (
            isinstance(provider, NativeProvider) or sum(1 for a in inputs[:count] if a > 0.0) > 1
        )
        face: FaceFlash | None = None
        result: EquilibriumResult | None = None
        if faced:
            assert provider is not None
            result, face = _claimed_face(point_id, point, provider, inputs, claim)
            signature = tuple(phase.render() for phase in result.signature)
        else:
            signature, result = _claimed_signature(point, claim), None
        if point.degenerate is not None and _saturated(
            self._claim_tm_min(point, inputs, claim, face), inputs, count
        ):
            raise StatePointRefusedError(point.degenerate)
        self._opened_dormant.discard(point_id)
        self._signatures[point_id] = signature
        self._cache.pop(point_id, None)
        self._solved.pop(point_id, None)
        self._tracked.pop(point_id, None)
        self._faces.pop(point_id, None)
        self._claimed.pop(point_id, None)
        if face is not None and result is not None:
            self._faces[point_id] = (_bits(inputs), face)
            self._claimed[point_id] = (_bits(inputs), result)
        return result

    # -- openings at an event in time (ADR 0066; `material.opening`); no steady path calls them --

    def anchor(self, point_id: str, inputs: Sequence[float]) -> bool:
        """Move an opened point's opening to its solution at `inputs`, an accepted state: its solved
        slots and T are claimed there (ADR 0081 D2: no flash, no Newton step) and its tracked trial
        phases kept. The next solves so start from the last accepted state, not from an opening the
        state has drifted away from. `False`, and nothing moved, for a point that needs none (its
        evaluation has no opening to start from: dormant, or without a face) and where the method
        now renders the slots otherwise (their order changed)."""
        self._no_edge(point_id)
        if point_id in self._opened_dormant or _dormant(inputs, self._points[point_id].count):
            return False
        t, pressure, slots = self._solution(point_id, inputs)
        if not slots:
            return False
        signature = self._signatures[point_id]
        try:
            self._claim(point_id, inputs, _claimed_state(signature, t, pressure, slots))
        except ClaimNotRenderedError:
            return False
        return True

    @_typed
    def open_at(self, point_id: str, inputs: Sequence[float], signature: PhaseSet) -> PhaseSet:
        """Open a point, solved in its present set at `inputs`, at the prescribed set `signature`
        (`material.opening`'s module docstring): the same set (`anchor`'s claim), a set without
        some slots, or one with a slot more, which opens at the fraction `SEED` and is meant for
        solves at other inputs (its exact amount here is 0). No flash; the kernel is not asked
        whether the set is right (`stability` answers that). A dormant point opens as `open`.
        `discover` at these inputs still flashes. Raises `DomainError` where the present set has no
        solution, no trial phase is known for the new slot, or the method refuses the claim."""
        self._no_edge(point_id)
        if point_id in self._opened_dormant or _dormant(inputs, self._points[point_id].count):
            return self.open(point_id, inputs).signature
        t, pressure, slots = self._solution(point_id, inputs)
        held = tuple(label(rendering) for rendering in self._signatures[point_id])
        changed, way = set_change(held, signature)
        rendered = tuple(phase.render() for phase in signature)
        if not slots:  # no face: the evaluation is the set's, from no opening
            self._claim(point_id, inputs, ClaimedState(rendered, t, pressure, ()))
        elif way == 0:
            self._claim(point_id, inputs, _claimed_state(rendered, t, pressure, slots))
        elif way < 0:
            self._open_without(point_id, inputs, (t, pressure, slots), rendered, changed)
        else:
            self._open_seeded(point_id, inputs, (t, pressure, slots), rendered, next(iter(changed)))
        return tuple(label(rendering) for rendering in self._signatures[point_id])

    def _no_edge(self, point_id: str) -> None:
        """`anchor` and `open_at` refuse a beta/P point: its set is its inputs' beta."""
        if self._points[point_id].form == "PBETA":
            raise ValueError(f"{point_id}: a beta/P point has no opening at an event")

    def _solution(
        self, point_id: str, inputs: Sequence[float]
    ) -> tuple[float, float, tuple[Slot, ...]]:
        """The opened point's T, P and solved slots at `inputs` (no slots without a face)."""
        point = self._points[point_id]
        found = self.evaluate(point_id, inputs)
        pressure = inputs[point.count + _spec_index(point, "P")]
        if point_id not in self._faces:
            return found.temperature, pressure, ()
        solved = self._solved.get(point_id)
        if solved is None or solved[0] != _bits(inputs):  # an evaluation from the cache
            self._cache.pop(point_id, None)
            self.evaluate(point_id, inputs)
            solved = self._solved[point_id]
        return solved[2], pressure, solved[1]

    def _claim(
        self,
        point_id: str,
        inputs: Sequence[float],
        claim: ClaimedState,
        tracked: tuple[Incipient, ...] | None = None,
    ) -> None:
        """`open_claimed` with the point's trial phases kept, or `tracked` in their place; the claim
        is not `discover`'s answer (it proves nothing about the set)."""
        kept = self._tracked.get(point_id) if tracked is None else tracked
        self.open_claimed(point_id, inputs, claim)
        self._claimed.pop(point_id, None)
        _put(self._tracked, point_id, kept)

    def _open_without(
        self,
        point_id: str,
        inputs: Sequence[float],
        solved: tuple[float, float, tuple[Slot, ...]],
        rendered: tuple[str, ...],
        leaving: Counter[tuple[str, str | None]],
    ) -> None:
        """`open_at` where slots leave."""
        provider = self._face_provider(self._points[point_id])
        assert provider is not None
        t, pressure, slots = solved
        total = np.array(inputs[: len(self._points[point_id].masses)], dtype=float)
        kept, gone = without(provider.face, slots, leaving, total)
        kept = labelled(kept, rendered)
        tracked = restarted(provider.face, gone, self._tracked.get(point_id, ()))
        several = np.count_nonzero(total) > 1  # one component has no tracked trial phase (`open`)
        self._claim(
            point_id,
            inputs,
            _claimed_state(rendered, t, pressure, kept),
            continued(provider.face, kept, tracked) if several else None,
        )

    def _open_seeded(
        self,
        point_id: str,
        inputs: Sequence[float],
        solved: tuple[float, float, tuple[Slot, ...]],
        rendered: tuple[str, ...],
        kind: tuple[str, str | None],
    ) -> None:
        """`open_at` where a slot of the family `kind` appears: from its tracked trial phase, else
        from the stability test's (one component, `indicator_untracked`), at the place of its
        chain that the method renders."""
        provider = self._face_provider(self._points[point_id])
        assert provider is not None
        face = provider_face(provider)
        t, pressure, slots = solved
        total = np.array(inputs[: len(self._points[point_id].masses)], dtype=float)
        tracked = self._tracked.get(point_id, ())
        entry = best_trial(tracked, kind)
        if entry is None:
            report = test_set(face, slots, t, pressure)
            entry = best_trial(open_tracking(face, slots, t, pressure, report), kind)
        if entry is None:
            raise DomainError(f"{point_id}: no trial phase is known for the new slot {kind[0]}")
        bulk, new = seeded(face, slots, entry, (t, pressure, total))
        others = tuple(e for e in tracked if e is not entry)
        refused: ClaimNotRenderedError | None = None
        for at in (k for k, name in enumerate(rendered) if label(name).family == kind[0]):
            both = labelled((*bulk[:at], new, *bulk[at:]), rendered)
            claim = _claimed_state(rendered, t, pressure, both)
            several = np.count_nonzero(total) > 1
            follow = continued(face, both, others) if several else None
            try:
                return self._claim(point_id, inputs, claim, follow)
            except ClaimNotRenderedError as error:
                refused = error
        assert refused is not None
        raise refused

    @_typed
    def _claim_tm_min(
        self, point: _Point, inputs: Sequence[float], claim: ClaimedState, face: FaceFlash | None
    ) -> float | None:
        """The scalar test's `tm_min` at a claim of one component, as `open`'s flash computes it
        at its answer: on the face, the flash's test of the claimed slots (`test_set`); without
        one, `phase.stability`'s scalar test of the claimed signature against the method's
        candidates. `None` at more than one component."""
        n = tuple(float(a) for a in inputs[: len(point.masses)])
        if sum(1 for a in n if a != 0.0) != 1:
            return None
        try:
            if face is not None:
                provider = self._face_provider(point)
                assert provider is not None
                return test_set(provider.face, face.slots, face.temperature, face.pressure).tm_min
            method = point.composition.provider
            context = EvaluationContext(point.composition.method, method.describe().data_sha256)
            active = tuple(label(rendering) for rendering in claim.signature)
            return stability(
                method, n, claim.temperature, claim.pressure, active, candidates_of(method), context
            ).tm_min
        except FlashError as error:
            raise DomainError(f"{point.point_id}: {error}") from error

    def phase_face(self, point_id: str) -> PhaseModelEvaluator | None:
        """The phase-model face the point's slots are evaluated on (`_face_provider`'s face),
        `None` for a method without one (ADR 0081 D3 reads it)."""
        provider = self._face_provider(self._points[point_id])
        return None if provider is None else provider.face

    @_typed
    def phase_outputs(
        self,
        point_id: str,
        model: str,
        temperature: float,
        pressure: float,
        x: tuple[float, ...],
    ) -> tuple[tuple[str, tuple[float, ...]], ...] | str:
        """ADR 0081 D3: every output of the point's phase model `model` at (T, P, x), by
        name, as floats in a fixed order: on a face (`phase_face`) every field of
        `face.evaluate` at every root (`present` as 1.0 or 0.0); without one the method's
        `evaluate_phase` of `h`, `s` (where described) and `lnphi_<c>` over x's support, each
        with its T, P and n derivatives. A refusal is its message."""
        point = self._points[point_id]
        face = self.phase_face(point_id)
        if face is not None:
            found = face.evaluate(
                model, np.array([temperature]), np.array([pressure]), np.array([x], dtype=float)
            )
            return _face_fields(found)
        provider = point.composition.provider
        context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
        components = provider.describe().components
        items = (
            "h",
            *(("s",) if "s" in provider.describe().properties else ()),
            *(f"lnphi_{c}" for c, a in zip(components, x, strict=True) if a > 0.0),
        )
        result = evaluate_state(provider, model, x, temperature, pressure, items, context)
        if isinstance(result, str):
            return result
        derivatives = ("T", "P", *(f"n_{c}" for c in components))
        return tuple(
            (
                "ln_phi" if item.startswith("lnphi_") else item,
                (
                    float(result.values[item]),
                    *(float(result.derivatives[item][d]) for d in derivatives),
                ),
            )
            for item in items
        )

    def _flash(
        self, point_id: str, inputs: Sequence[float]
    ) -> tuple[EquilibriumResult, FaceFlash | None]:
        point = self._points[point_id]
        if not point.candidates:
            raise ValueError(f'{point_id} declares its phase; only candidates "method" open')
        if _dormant(inputs, point.count):
            return _dormant_result(point, len(inputs)), None
        if point.form == "PBETA":
            _beta_refusal(point, inputs)
        self._count_label_input(point_id)
        provider = point.composition.provider
        context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
        basis = point.basis
        try:
            if isinstance(provider, NativeProvider):
                native = native_flash if point.reacting is None else reactive_flash
                if not EXACT_REUSE.get():
                    return native(
                        tuple(inputs), point.spec, "method", provider, basis, point=point_id
                    )
                # P1-1 (PERF-plan §5): the flash is a function of the point and the inputs alone
                # (F5-W2a3 R2); an exact repeat on this model returns the stored answer, and every
                # caller's bookkeeping runs on it as on a fresh one.
                bits = _bits(inputs)
                stored = self._native.get(point_id)
                if stored is not None and stored[0] is point and stored[1] == bits:
                    return stored[2]
                found = freeze(
                    native(tuple(inputs), point.spec, "method", provider, basis, point=point_id)
                )
                self._native[point_id] = (point, bits, found)
                return found
            faced = self._face_provider(point)
            if (
                isinstance(faced, DelegatedProvider)
                and sum(1 for a in inputs[: len(point.masses)] if a > 0.0) > 1
            ):
                return delegated_flash(
                    tuple(inputs), point.spec, "method", faced, basis, point=point_id
                )
            return _plain_flash(point, provider, tuple(inputs), basis, context), None
        except FlashRefusedError as error:
            raise StatePointRefusedError(error.coded) from error
        except FlashError as error:
            raise DomainError(f"{point_id}: {error}") from error

    def indicators(self, point_id: str, inputs: Sequence[float]) -> Indicators:
        """ADR 0064 D5: the opened point's indicators at its solved (T, P) at `inputs`
        (`phase.indicators`): at C = 1 in closed form, at C > 1 a native point's tracked ι
        (`_native_test`); none at π = C + 1, where every candidate is active. Raises
        `DomainError` when the point or the method refuses there."""
        point = self._points[point_id]
        signature = self._signatures.get(point_id)
        count = point.count
        if _dormant(inputs, count):  # sheet C4: nothing to test
            return Indicators(INACTIVE_LABEL, inputs[count + _spec_index(point, "P")], ())
        if signature is not None and (
            point.reacting is None and len(signature) > _present(point, inputs)
        ):
            pressure = dict(zip((name for name, _ in point.spec), inputs[count:], strict=True))
            return Indicators(self.evaluate(point_id, inputs).temperature, pressure["P"], ())
        return self._at_solved_state(point_id, inputs, indicators)

    def stability(self, point_id: str, inputs: Sequence[float]) -> StabilityReport:
        """The scalar test (`phase.stability`) of the opened point's active set at its solved
        (T, P) at `inputs`: the attempt contract's closure. Raises as `indicators`. A dormant
        point (sheet C4) has no active phase to test: no trial, no witness."""
        if _dormant(inputs, self._points[point_id].count):
            return _DORMANT_STABILITY
        return self._at_solved_state(point_id, inputs, stability)

    @_typed
    def _at_solved_state[R](
        self,
        point_id: str,
        inputs: Sequence[float],
        test: Callable[
            [EvaluatingMethod, tuple[float, ...], float, float, PhaseSet, PhaseSet, Any], R
        ],
    ) -> R:
        point = self._points[point_id]
        signature = self._signatures.get(point_id)
        if signature is None:
            raise DomainError(f"{point_id}: not opened")
        evaluation = self.evaluate(point_id, inputs)
        provider = point.composition.provider
        if point_id in self._faces and self._face_provider(point) is not None:
            return self._native_test(point, inputs, test is indicators)  # type: ignore[return-value]
        count = len(point.masses)
        pressure = dict(zip((name for name, _ in point.spec), inputs[count:], strict=True))["P"]
        context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
        try:
            return test(
                provider,
                tuple(inputs[:count]),
                evaluation.temperature,
                pressure,
                tuple(label(family) for family in signature),
                tuple(label(family) for family in point.candidates),
                context,
            )
        except FlashError as error:
            raise DomainError(f"{point_id}: {error}") from error

    @_typed
    def reaction_record(self, point_id: str, inputs: Sequence[float]) -> ReactionRecord | None:
        """The evidence of an opened point with a conserved basis at `inputs` (ADR 0082); `None`
        for any other point and a dormant one."""
        point = self._points[point_id]
        if point.reacting is None or _dormant(inputs, point.count):
            return None
        provider, (opened, face) = self._face_provider(point), self._faces[point_id]
        assert provider is not None
        return _reactive_solved(point, provider, (face, opened), tuple(inputs))[2]

    def mark_label_inputs(self, positions: Mapping[str, frozenset[int]]) -> None:
        """D8: the input positions (amounts first, then the two spec values) that hold a label
        at the current opening, by point; replaces the previous marking (`LabelInputCounter`)."""
        self._label_inputs = {p: found for p, found in positions.items() if found}

    def _count_label_input(self, point_id: str) -> None:
        if point_id in self._label_inputs:
            LABEL_INPUTS.count += 1

    def opened_dormant(self, point_id: str) -> bool:
        """Whether the point's last opening found it dormant (sheet C4: no flash; its signature
        the first candidate's, every slot inactive for the no-read rule, ADR 0065 D6)."""
        return point_id in self._opened_dormant

    def signature(self, point_id: str) -> tuple[str, ...] | None:
        """The opened point's active phases rendered, in canonical order: a chain's first slot
        renders as its family, a further one `<family>.<k>` (`None` before an opening or for a
        declared-phase point)."""
        return self._signatures.get(point_id)

    def _evaluate_open(
        self, point: _Point, signature: tuple[str, ...], inputs: tuple[float, ...]
    ) -> PointEvaluation:
        """An opened point at its signature: π = 1 is the declared-phase evaluation at the active
        phase (one float path, D-S3), π = 2 `phase.fixed_set`'s C = 1 reduction. Per-phase
        outputs of an inactive candidate are +0.0 with a +0.0 row (Q5.R7). A native method's
        point is its face's (module docstring)."""
        if point.point_id in self._faces:
            return self._evaluate_face(point, inputs)
        if len(signature) == 2:
            return self._evaluate_two_phase(point, signature, inputs)
        (family,) = signature
        if point.form == "PBETA":  # W3-WO3b-F1: β fixes no state at a dormant opening's one family
            raise DomainError(f"{point.point_id}: state_outside_domain({point.point_id})")
        inactive = tuple(f"{c}." for c in point.candidates if c != family)
        shown = tuple(o for o in point.outputs if not o.startswith(inactive))
        # the channels (ruling 5): `<family>.h` evaluated beside the outputs when not one
        # (each output's value and row are its own, `_evaluate`)
        channels = {item: f"{family}.{item}" for item in point.channels}
        wanted = (*shown, *(o for o in channels.values() if o not in shown))
        found = self._evaluate(replace(point, phase=family, outputs=wanted), inputs)
        by_name = dict(zip(wanted, zip(found.values, found.jacobian, strict=True), strict=True))
        by_channel = {item: [by_name[o]] for item, o in channels.items()}
        values, rows = zip(
            *(by_name.get(o) or _inactive_output(o, len(inputs)) for o in point.outputs),
            strict=True,
        )
        return PointEvaluation(
            tuple(values),
            tuple(rows),
            found.temperature,
            found.iterations,
            found.residual,
            found.scaled_residual,
            (_sum(inputs[: len(point.masses)]),),
            phase_amounts=(tuple(inputs[: len(point.masses)]),),
            phase_amount_rows=(
                tuple(
                    tuple(1.0 if j == c else 0.0 for j in range(len(inputs)))
                    for c in range(len(point.masses))
                ),
            ),
            phase_models=(family,),
            **_channel_members(by_channel),
        )

    @_typed
    def _evaluate_two_phase(
        self, point: _Point, signature: tuple[str, ...], inputs: tuple[float, ...]
    ) -> PointEvaluation:
        provider = point.composition.provider
        count = len(point.masses)
        n = inputs[:count]
        pressure = dict(zip((name for name, _ in point.spec), inputs[count:], strict=True))["P"]
        context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
        support = [c for c in range(count) if n[c] > 0.0]
        if len(support) != 1:
            raise DomainError(f"{point.point_id}: two phases need one component with n > 0")
        (index,) = support
        active = tuple(label(family) for family in signature)
        try:
            solution = solve_fixed_set(provider, active, inputs, point.spec, point.masses, context)
        except FlashError as error:
            raise DomainError(f"{point.point_id}: {error}") from error
        if point.form != "PBETA":  # a βP point keeps its pair (ADR 0064 Amendment 9)
            _refuse_vanished(point, signature, solution.amounts, n[index])
        temperature = solution.temperature
        is_p = tuple(False for _ in n) + tuple(name == "P" for name, _ in point.spec)
        width = len(inputs)
        sums: dict[str, list[float]] = {}
        values: dict[str, tuple[float, tuple[float, ...]]] = {
            "T": (temperature, solution.temperature_row)
        }
        channels = point.no_channels()
        case = _TwoPhase(provider, point, solution, index, is_p, width, values, sums, channels)
        for family, amount, amount_row in zip(
            signature, solution.amounts, solution.amount_rows, strict=True
        ):
            own = tuple(amount if c == index else 0.0 for c in range(count))
            empty = point.form == "PBETA" and amount == 0.0  # F6GAP rulings §2.2, E1 and E2
            items = sorted(
                {*point.channels} | _items(point.outputs, "") | _items(point.outputs, family)
            )
            found = evaluate_state(
                provider, family, n if empty else own, temperature, pressure, tuple(items), context
            )
            if isinstance(found, str):
                raise DomainError(f"{point.point_id}: {family} at saturation: {found}")
            _two_phase_outputs(case, family, found, own, amount_row, n if empty else None)
        for output, total in sums.items():
            values[output] = (total[0], tuple(total[1:]))
        zero = (0.0, tuple(0.0 for _ in inputs))
        found_values, rows = zip(*(values.get(o, zero) for o in point.outputs), strict=True)
        mass = 0.0
        for amount, molar_mass in zip(n, point.masses, strict=True):
            mass += molar_mass * amount
        row_scale = mass * self.point_scales(point.point_id).row
        scaled = solution.residual / row_scale if row_scale > 0.0 else math.inf
        return PointEvaluation(
            tuple(found_values),
            tuple(rows),
            temperature,
            0,
            solution.residual,
            scaled,
            solution.amounts,
            phase_amounts=tuple(
                tuple(a if c == index else 0.0 for c in range(count)) for a in solution.amounts
            ),
            phase_amount_rows=tuple(
                tuple(tuple(r) if c == index else tuple(0.0 for _ in r) for c in range(count))
                for r in solution.amount_rows
            ),
            phase_models=signature,
            **_channel_members(channels),
        )

    @_typed
    def _evaluate_face(self, point: _Point, inputs: tuple[float, ...]) -> PointEvaluation:
        """A native method's opened point at `inputs` (module docstring)."""
        provider = self._face_provider(point)
        assert provider is not None
        reading = provider_face(provider)  # DECISION PERF-VCM-3
        opened, found = self._faces[point.point_id]
        width, count = len(point.masses), point.count
        n = inputs[:width]
        names = [name for name, _ in point.spec]
        by_name = dict(zip(names, inputs[count:], strict=True))
        pressure = by_name["P"]
        form = cast(Literal["TP", "PH", "PS", "PBETA"], point.form)
        absent = tuple(c for c in range(width) if self.entering and not n[c] > 0.0)
        aim: _Aim = (0.0, None, None)
        reader = provider
        if point.reacting is not None:  # its rows have the absent components' columns
            absent = ()
            n, solved, _ = _reactive_solved(point, provider, (found, opened), inputs)
        else:
            aim = _face_target(provider, point, by_name, n)
            if absent and isinstance(provider, DelegatedProvider):
                reader = provider.entering
            entering = reading if reader is provider else provider_face(reader)
            solved = _face_solved(
                point, reading, (found, opened), inputs, form, by_name, aim,
                entering=entering if absent else None,
            )  # fmt: skip
        slots, t, ln_f, iterations, incipient, rows = solved
        z = np.asarray(n, dtype=float)
        self._solved[point.point_id] = (_bits(inputs), slots, t, ln_f)
        order = [k % width for k in range(count)]  # every inlet has the column of the sum
        order += [width if name != "P" else width + 1 for name in names]
        width = len(inputs)
        is_p = count + names.index("P")
        d_t = [float(rows.temperature[j]) for j in order]
        acc = _FaceAcc({"T": (t, tuple(d_t))}, {}, {}, [], [], point.no_channels())
        members = Counter(slot.phase.family for slot in slots)
        read = _FaceRead(reader, point, t, pressure, rows, order, d_t, is_p, width, members, absent)
        for k, slot in enumerate(slots):
            _slot_outputs(read, k, slot, acc)
        values = acc.values
        for output, total in acc.sums.items():
            values[output] = (total[0], tuple(total[1:]))
        for family, by_output in acc.pooled.items():
            values.update(_pooled(f"{family}.n", by_output, width))
        if incipient is not None:
            column = count + names.index("beta")
            state = (t, pressure, z, aim[0])
            _incipient_rows(read, values, slots, incipient, state, column)
        found_values, found_rows = zip(
            *(values.get(o) or _inactive_output(o, len(inputs)) for o in point.outputs),
            strict=True,
        )
        residual = rows.residual
        scaled = self._scaled_residual(point, residual, incipient, z, n)
        return PointEvaluation(
            tuple(found_values),
            tuple(found_rows),
            t,
            iterations,
            residual,
            scaled,
            tuple(_sum(s.n) for s in slots),
            tuple(s.root for s in slots),
            tuple(acc.phase_amounts),
            tuple(acc.phase_rows),
            phase_models=tuple(s.model for s in slots),
            no_derivative=self._without_derivative(point, absent, rows, order[:count]),
            **_channel_members(acc.channels),
        )

    def _without_derivative(
        self, point: _Point, absent: tuple[int, ...], rows: FaceRows, columns: Sequence[int]
    ) -> tuple[int, ...]:
        """`_evaluate_face`'s `no_derivative`: the amount inputs, `columns` their components, whose
        column is none: all of `absent` where the entropy enters (`_entropic`), but at a conserved
        basis, else those the rows name. Empty without `entering`."""
        if not self.entering:
            return ()
        entropic = point.reacting is None and _entropic(point)
        named = absent if entropic else rows.no_derivative
        return tuple(j for j, c in enumerate(columns) if c in named)

    def _scaled_residual(
        self,
        point: _Point,
        residual: float,
        incipient: Slot | None,
        z: NDArray[np.float64],
        n: tuple[float, ...],
    ) -> float:
        """`_evaluate_face`'s spec residual scaled: at PBETA over n (with an incipient slot Σ W − 1
        as it is), else over the point's mass times its spec-row scale (`point_scales`)."""
        if point.form == "PBETA":  # Q-S1-3: n_V − β n over n (`_newton`'s scale); Σ W − 1 as it is
            return residual if incipient is not None else residual / float(z.sum())
        mass = _sum([m * a for m, a in zip(point.masses, n, strict=True)])
        row_scale = mass * self.point_scales(point.point_id).row
        return residual / row_scale if row_scale > 0.0 else math.inf

    @_typed
    def _native_test(
        self, point: _Point, inputs: Sequence[float], screen: bool
    ) -> Indicators | StabilityReport:
        """The face's tangent-plane test at the opened native point's solved state: the closure's
        `StabilityReport`, or as the screen's `Indicators` its least tm* at the witness's id."""
        provider = self._face_provider(point)
        assert provider is not None
        reading = provider_face(provider)  # DECISION PERF-VCM-3
        bits, slots, t, ln_f = self._solved[point.point_id]
        if bits != _bits(inputs):
            self._cache.pop(point.point_id, None)
            self.evaluate(point.point_id, inputs)
            bits, slots, t, ln_f = self._solved[point.point_id]
        pressure = inputs[point.count + _spec_index(point, "P")]
        previous = self._tracked.get(point.point_id)
        try:
            tracked = None if previous is None else track(reading, slots, t, pressure, previous)
            found = (
                None
                if tracked is None
                else tracked_indicators(point.point_id, t, pressure, tracked)
            )
            if screen and found is not None and not found.untracked:
                self._tracked[point.point_id] = cast(tuple[Incipient, ...], tracked)
                return found
            opened, face = self._faces[point.point_id]
            flashed = point.reacting is not None and opened == bits  # the flash's own test, 2.4
            tested = face.stability if flashed else test_set(reading, slots, t, pressure)
            report = native_report(tested, slots, ln_f)
        except FlashError as error:
            raise DomainError(f"{point.point_id}: {error}") from error
        if tracked is not None and found is not None:
            self._tracked[point.point_id] = tracked
            if screen:  # an untracked slot falls to the closure, the full trial search
                return replace(found, closure=report)
            return replace(report, incipient=tracked)
        if not screen:
            return report
        iota = () if report.witness is None else ((report.witness, float(report.tm_min or 0.0)),)
        return Indicators(t, pressure, iota)

    def _face_provider(self, point: _Point) -> NativeProvider | DelegatedProvider | None:
        """The face an opened point is flashed and evaluated on (F5-WO2b design note 5.4): a
        native method itself; a delegating method's delegated face, one per composition, built
        on the context its point evaluations use (taken at several components only, `_flash`);
        `None` for a method without one."""
        provider = point.composition.provider
        if isinstance(provider, NativeProvider):
            return provider
        key = point.composition.key
        if key not in self._delegated:
            face = delegated_face(provider)
            context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
            self._delegated[key] = (
                None if face is None else DelegatedProvider(DelegatedFace(provider, context))
            )
        return self._delegated[key]

    @_typed
    def _evaluate(self, point: _Point, inputs: tuple[float, ...]) -> PointEvaluation:
        provider = point.composition.provider
        if isinstance(provider, NativeProvider):
            (evaluation,) = self._evaluate_native((point,), (inputs,))
            return evaluation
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
            target, _ = spec_target(kinds[name], spec[name], n, point.masses, mass)
            row_scale = mass * self.point_scales(point.point_id).row

            try:
                solved = one_phase_temperature(
                    provider, point.phase, n, name, target, pressure, context
                )
            except PointSolveError as error:
                raise DomainError(f"{point.point_id}: {error}") from error
            temperature, iterations = solved.temperature, solved.iterations
            residual = solved.sample.residual
            scaled = residual / row_scale if row_scale > 0.0 else math.inf
        items = sorted(
            {"h"} | ({"s"} if point.form == "PS" else set()) | _items(point.outputs, point.phase)
        )
        found = evaluate_state(
            provider, point.phase, n, temperature, pressure, tuple(items), context
        )
        if isinstance(found, str):
            raise DomainError(f"{point.point_id}: {found}")
        partials = [
            output_partials(provider, output, point.phase, found, n, temperature)
            for output in point.outputs
        ]
        d_t = one_phase_sensitivities(point.form, provider, found, n, spec, kinds, point.masses)
        values = tuple(p[0] for p in partials)
        rows = tuple(_total(p, d_t, point.spec) for p in partials)
        return PointEvaluation(values, rows, temperature, iterations, residual, scaled)

    def evaluate_many(
        self, point_ids: Sequence[str], inputs: Sequence[Sequence[float]]
    ) -> list[PointEvaluation]:
        """`evaluate` of several declared-phase points of one native composition: the points
        the exact cache does not hold are evaluated in one vectorised call (D7); each result is
        the one `evaluate` gives (the solve and the face are per point, `_evaluate_native`)."""
        found: dict[int, PointEvaluation] = {}
        keys: list[tuple[Any, ...]] = []
        missing: list[int] = []
        for k, (point_id, values) in enumerate(zip(point_ids, inputs, strict=True)):
            point = self._points[point_id]
            if (
                point.candidates
                or not isinstance(point.composition.provider, NativeProvider)
                or _dormant(values, point.count)
            ):
                found[k] = self.evaluate(point_id, values)
                keys.append(())
                continue
            self._count_label_input(point_id)
            key = (*point.key_prefix, _bits(values))
            keys.append(key)
            cached = self._cache.get(point_id)
            if cached is not None and cached[0] == key:
                found[k] = cached[1]
            else:
                missing.append(k)
        if missing:
            evaluated = self._evaluate_native(
                tuple(self._points[point_ids[k]] for k in missing),
                tuple(tuple(inputs[k]) for k in missing),
            )
            for k, evaluation in zip(missing, evaluated, strict=True):
                evaluation = self._named(self._points[point_ids[k]], inputs[k], evaluation)
                self._cache[point_ids[k]] = (keys[k], evaluation)
                found[k] = evaluation
        return [found[k] for k in range(len(point_ids))]

    @_typed
    def _evaluate_native(
        self, points: tuple[_Point, ...], inputs: tuple[tuple[float, ...], ...]
    ) -> list[PointEvaluation]:
        """D7's vectorised evaluation of declared-phase points of one native composition (all
        at one phase): a PH or PS point solves T by Newton on F(T) = target (F = Ḣ or Ṡ on the
        convention), each point stepped alone until |ΔT| ≤ 1e-13·T (at most 50 steps; the face
        is called on the unconverged points only, so a point's iterates do not depend on the
        others), from the box midpoint, on the largest root (DECISION F4-WO5b-2); outputs and
        their rows then follow `material.point_eval`'s functions, the delegating float path.
        Raises `DomainError` naming the first point that fails."""
        provider = points[0].composition.provider
        assert isinstance(provider, NativeProvider)
        phase = points[0].phase
        count = len(provider.describe().components)
        n = np.array([values[:count] for values in inputs], dtype=float)
        specs = [
            dict(zip((name for name, _ in p.spec), values[count:], strict=True))
            for p, values in zip(points, inputs, strict=True)
        ]
        pressure = np.array([spec["P"] for spec in specs])
        box = provider.describe().domain["T"]
        temperature = np.array(
            [
                spec["T"] if p.form == "TP" else 0.5 * (box[0] + box[1])
                for p, spec in zip(points, specs, strict=True)
            ]
        )
        iterations = np.zeros(len(points), dtype=int)
        call = _Native(provider, points, phase, n, specs, pressure, box, temperature, iterations)
        targets, active, offsets = _native_targets(call)
        _native_temperatures(call, active, offsets)
        items = sorted(
            set().union(
                *(
                    {"h"} | ({"s"} if p.form == "PS" else set()) | _items(p.outputs, phase)
                    for p in points
                )
            )
        )
        results = provider.evaluate_points(phase, temperature, pressure, n, items)
        found = []
        for k, (_, _, result) in enumerate(zip(points, specs, results, strict=True)):
            found.append(self._native_result(call, k, result, targets))
        return found

    def _native_result(
        self, call: _Native, k: int, result: Any, targets: list[float]
    ) -> PointEvaluation:
        """`_evaluate_native`'s point `k` at its solved T from the face's `result` there: its
        spec residual (scaled as `point_scales`), its outputs and their rows."""
        provider, phase, p, spec = call.provider, call.phase, call.points[k], call.specs[k]
        if isinstance(result, str):
            raise DomainError(f"{p.point_id}: {result}")
        amounts = tuple(float(a) for a in call.n[k])
        t = float(call.temperature[k])
        residual = scaled = 0.0
        if p.form != "TP":
            name = "h" if p.form == "PH" else "s"
            achieved, _, _, _ = extensive(provider, name, result, amounts)
            mass = _sum([m * a for m, a in zip(p.masses, amounts, strict=True)])
            row_scale = mass * self.point_scales(p.point_id).row
            residual = achieved - targets[k]
            scaled = residual / row_scale if row_scale > 0.0 else math.inf
        partials = [output_partials(provider, o, phase, result, amounts, t) for o in p.outputs]
        d_t = one_phase_sensitivities(
            p.form, provider, result, amounts, spec, dict(p.spec), p.masses
        )
        return PointEvaluation(
            tuple(q[0] for q in partials),
            tuple(_total(q, d_t, p.spec) for q in partials),
            t,
            int(call.iterations[k]),
            residual,
            scaled,
        )

    def _open_families(self, point: _Point) -> tuple[str, ...]:
        """An opened point's active families, else its candidates (empty when declared)."""
        return self._signatures.get(point.point_id, point.candidates)

    def entries_read(self, point_id: str) -> tuple[EntryRead, ...]:
        """D7 / ADR 0067 D6: the record entries the point reads (module docstring)."""
        point = self._points[point_id]
        composition = point.composition
        native = isinstance(composition.provider, NativeProvider)
        if not native and _delegate(composition).rule == "identity":
            return ()
        support: set[str] = set()
        for model in composition.provider.describe_method().phase_models:
            if model.phase == point.phase or model.phase in self._open_families(point):
                support.update(model.support)
        found: list[EntryRead] = []
        for component, sha in self._lock.components(composition.substream):
            if component not in support:
                continue
            _entry_reads(found, component, sha, self._lock.record(sha).get("entries", ()), native)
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
            for name in (*p.inputs.names, *(s for s, _ in p.spec))
        )
        self._output_ids = tuple(f"{p.point_id}.{o}" for p in points for o in p.outputs)
        pattern: list[tuple[int, int]] = []
        row = column = 0
        self._offsets: list[tuple[int, int]] = []
        for p in points:
            width = p.count + 2
            self._offsets.append((row, column))
            pattern.extend(
                (row + i, column + j) for i in range(len(p.outputs)) for j in range(width)
            )
            row += len(p.outputs)
            column += width
        self._pattern = tuple(pattern)
        #: A native composition's declared-phase points evaluate in one call (D7).
        self._native = all(
            isinstance(p.composition.provider, NativeProvider) and not p.candidates for p in points
        )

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
        if self._native:
            slices = [
                inputs[column : column + p.count + 2]
                for p, (_, column) in zip(self.points, self._offsets, strict=True)
            ]
            evaluations = self._model.evaluate_many([p.point_id for p in self.points], slices)
            return [
                (row, column, e)
                for (row, column), e in zip(self._offsets, evaluations, strict=True)
            ]
        found = []
        for p, (row, column) in zip(self.points, self._offsets, strict=True):
            width = p.count + 2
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


def _claimed_state(
    signature: tuple[str, ...], t: float, pressure: float, slots: Sequence[Slot]
) -> ClaimedState:
    """The claim (ADR 0081 D1) of solved `slots`, in the signature's order."""
    return ClaimedState(
        signature, t, pressure, tuple(ClaimedSlot(s.model, s.root, s.n) for s in slots)
    )


def _channel_members(channels: Mapping[str, _Channel]) -> dict[str, Any]:
    """`PointEvaluation`'s members of the slot channels: `phase_enthalpies` and its rows from `h`,
    `phase_volumes` and its rows from `v` (absent, so empty, where the point reads none)."""
    names = {"h": ("phase_enthalpies", "phase_enthalpy_rows")}
    names["v"] = ("phase_volumes", "phase_volume_rows")
    members: dict[str, Any] = {}
    for item, read in channels.items():
        value, row = names[item]
        members[value] = tuple(y for y, _ in read)
        members[row] = tuple(r for _, r in read)
    return members


def _claimed_face(
    point_id: str,
    point: _Point,
    provider: NativeProvider | DelegatedProvider,
    inputs: Sequence[float],
    claim: ClaimedState,
) -> tuple[EquilibriumResult, FaceFlash]:
    """`open_claimed` on a face: `claimed_flash` at the claim's slots (labelled from its
    signature) and T; `ClaimNotRenderedError` where the face renders those slots otherwise."""
    slots = tuple(
        Slot(label(rendering), s.model, 0 if s.root is None else s.root, s.n)
        for rendering, s in zip(claim.signature, claim.slots, strict=True)
    )
    try:
        result, face = claimed_flash(
            tuple(inputs),
            point.spec,
            provider,
            FlashBasis(point.masses),
            slots,
            claim.temperature,
            point=point_id,
        )
    except FlashError as error:
        raise DomainError(f"{point_id}: {error}") from error
    rendered = tuple((s.phase.render(), s.model, s.root, s.n) for s in face.slots)
    if rendered != tuple(
        (r, s.model, s.root, s.n) for r, s in zip(claim.signature, slots, strict=True)
    ):
        raise ClaimNotRenderedError(
            f"{point_id}: the claimed slots render "
            f"{tuple(s.phase.render() for s in face.slots)}, not {claim.signature}"
        )
    return result, face


def _face_fields(found: PhaseModelValues) -> tuple[tuple[str, tuple[float, ...]], ...]:
    """`phase_outputs` on a face: every field of `face.evaluate`'s answer `found` at every root,
    by name, `present` and `character` first."""
    fields: list[tuple[str, tuple[float, ...]]] = [
        ("present", tuple(float(v) for v in np.ravel(found.present))),
        ("character", tuple(float(v) for v in np.ravel(found.character))),
    ]
    for name in ("ln_phi", "h", "s", "v", "rho"):
        values = getattr(found, name)
        for part in ("value", "d_t", "d_p", "d_n"):
            key = name if part == "value" else f"{name}.{part}"
            fields.append((key, tuple(float(v) for v in np.ravel(getattr(values, part)))))
    return tuple(fields)


def _entry_reads(
    found: list[EntryRead], component: str, sha: str, entries: Any, native: bool
) -> None:
    """`entries_read`'s reads of one component's record `sha` into `found`: each entry (a native
    method's only where `ENTRIES_READ` names its property) with its validity box."""
    for entry in entries:
        if native and entry["property"] not in ENTRIES_READ:
            continue
        phase = entry.get("phase")
        validity = {
            variable: (float(bounds[0]), float(bounds[1]))
            for variable, bounds in sorted(entry.get("validity", {}).items())
        }
        name = entry["property"] if phase is None else f"{entry['property']}:{phase}"
        found.append(EntryRead(component, name, sha, validity))


def _degenerate(result: EquilibriumResult, inputs: Sequence[float], count: int) -> bool:
    """Sheet C3 at an XP point's opening (DECISION F6-W5b2b-3): (T, P) does not fix the state of
    a pure fluid exactly at saturation, where the flash's one-component stability test finds the
    inactive candidate exactly as stable as the active one (`tm_min == 0.0`, ADR 0064 D1's
    scalar test); a mixture's TP state is fixed by (T, P)."""
    return _saturated(result.stability.tm_min, inputs, count)


def _saturated(tm_min: float | None, inputs: Sequence[float], count: int) -> bool:
    """`_degenerate`'s rule on a scalar test's `tm_min` (`open`'s and `open_claimed`'s)."""
    support = sum(1 for amount in inputs[:count] if amount != 0.0)
    return support == 1 and tm_min == 0.0


def _put[V](store: dict[str, V], key: str, value: V | None) -> None:
    """`store[key] = value`, or `key` dropped when `value` is `None` (`restore_openings`)."""
    if value is None:
        store.pop(key, None)
    else:
        store[key] = value


def _chained(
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


def _present(point: _Point, inputs: Sequence[float]) -> int:
    """The components with an amount in some inlet."""
    width = len(point.masses)
    return sum(1 for c in range(width) if any(inputs[c : point.count : width]))


def _reacting_admitted(
    point_id: str,
    provider: object,
    spec: tuple[tuple[str, str], tuple[str, str]],
    method: str,
    discovered: bool,
) -> None:
    """`state_point`'s checks of a point with a conserved basis: the method's candidates, and what
    the phase service answers (`reactive.conserved_basis_refusal`)."""
    if not discovered:
        raise ValueError(f'{point_id}: a conserved basis takes a candidates "method" point')
    refusal = conserved_basis_refusal(provider, spec, method, point_id)
    if refusal is not None:
        raise StatePointRefusedError(refusal.coded)


def _entropic(point: _Point) -> bool:
    """Whether the entropy enters the point's rows: its specification or an output."""
    return point.form == "PS" or any(
        output == "entropy_flow" or output.endswith(".s") for output in point.outputs
    )


def _entering_partials(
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


def _without_columns(found: PointEvaluation, columns: Sequence[int]) -> PointEvaluation:
    """`found` with +0.0 in the input columns `columns` of every row."""
    if not columns:
        return found

    def cut(rows: Sequence[tuple[float, ...]]) -> tuple[tuple[float, ...], ...]:
        return tuple(tuple(0.0 if j in columns else d for j, d in enumerate(r)) for r in rows)

    return replace(
        found,
        jacobian=cut(found.jacobian),
        phase_amount_rows=tuple(cut(rows) for rows in found.phase_amount_rows),
        phase_enthalpy_rows=cut(found.phase_enthalpy_rows),
        phase_volume_rows=cut(found.phase_volume_rows),
    )


def _dormant(inputs: Sequence[float], count: int) -> bool:
    """Sheet C4: the point's input amounts (its first `count` inputs) are all exactly `+0.0`
    after signed-zero normalisation (Q1.R4, decided on the amounts)."""
    return count > 0 and all(normalize_zero(float(a)) == 0.0 for a in inputs[:count])


def _inactive_output(output: str, width: int) -> tuple[float, tuple[float, ...]]:
    """An output nobody evaluated (an inactive slot, a dormant point): an amount or an extensive
    flow `+0.0`, anything else the label; its row `+0.0` throughout (Q5.R7, sheet C4)."""
    amount = output in _EXTENSIVE or output.endswith(".n")
    return (0.0 if amount else INACTIVE_LABEL), (0.0,) * width


def _dormant_evaluation(point: _Point, width: int) -> PointEvaluation:
    """Sheet C4 (ADR 0065 D6): a dormant point is not evaluated; every output the label (an
    amount or a flow `+0.0`) with derivative `+0.0`, no active phase."""
    values, rows = zip(*(_inactive_output(o, width) for o in point.outputs), strict=True)
    return PointEvaluation(tuple(values), tuple(rows), INACTIVE_LABEL, 0, 0.0, 0.0)


def _dormant_result(point: _Point, width: int) -> EquilibriumResult:
    """The opening of a dormant point (DECISION F6-W4b3a-2): no flash and no active phase; its
    signature, which the `phase_set` coordinate needs non-empty, is the first candidate's."""
    return EquilibriumResult(
        (),
        (label(point.candidates[0]),),
        _DORMANT_STABILITY,
        _DORMANT_RECORDS,
        INACTIVE_LABEL,
        (0.0,) * width,
        (),
        0.0,
        0,
        "one_phase",
    )


def _claimed_signature(point: _Point, claim: ClaimedState) -> tuple[str, ...]:
    """A faceless claim's opening signature: the claim's, except at a βP edge on the
    saturated-β route, whose claim holds the bulk alone (F6GAP rulings §2.4 item 1): the opening
    re-creates the saturated pair (§2.1), the empty family evaluated at the whole amount (E1)."""
    provider = point.composition.provider
    if point.form == "PBETA" and len(claim.signature) == 1 and saturated_beta(provider):
        return tuple(phase.render() for phase in saturated_pair())
    return claim.signature


def _beta_admitted(
    provider: ComposedProvider | NativeProvider, discovered: bool, names: Sequence[str]
) -> None:
    """W3 rulings §17.4 item 2: a βP point registers only as a `candidates: "method"` point of a
    native method on a face where β names a phase (`beta_phase`), or of a delegating pure fluid
    (`saturated_beta`, F6GAP rulings §2.1), else `state_point_spec:beta/P`."""
    native = isinstance(provider, NativeProvider) and beta_phase(provider.face) is not None
    if not (discovered and (native or saturated_beta(provider))):
        raise _refusal(f"state_point_spec:{'/'.join(names)}", BETA_FOUNDATION)


def _beta_refusal(point: _Point, inputs: Sequence[float]) -> None:
    """W3 rulings §17.4 item 2: a βP point's value-dependent refusals, from the inputs' β before
    any flash (so `open`, `discover` and `settle` raise them alike): an edge (β 0 or 1) on a face
    with a VAPOR model (`split_edge`: the incipient's family is inactive, Q5.R7, so its one-sided
    β column cannot be reported), an interior β on a `single` face (`single_interior`: no counted
    set through the fixed-set solve). On a delegating pure fluid (F6GAP rulings §2.3) a β not
    finite or outside [0, 1] is `invalid_spec`."""
    beta = inputs[len(point.masses) + _spec_index(point, "beta")]
    provider = point.composition.provider
    if not isinstance(provider, NativeProvider):  # registration admits only `saturated_beta`
        if not 0.0 <= beta <= 1.0:
            params = {"point": point.point_id, "quantity": "beta", "value": repr(beta)}
            raise StatePointRefusedError(Coded("invalid_spec", params))
        return
    phase = beta_phase(provider.face)
    edge = beta in (0.0, 1.0)
    if phase == "VAPOR" and edge:
        raise _refusal("state_point:PBETA:split_edge", BETA_FOUNDATION)
    if phase == "vapour_like" and not edge:
        raise _refusal("state_point:PBETA:single_interior", BETA_FOUNDATION)


#: `_face_target`'s answer: the target, its partials, β's phase.
type _Aim = tuple[float, tuple[NDArray[np.float64], float] | None, str | None]
#: `_face_solved`'s: slots, T, the ln f residual, iterations, the incipient slot, the rows.
type _Solved = tuple[tuple[Slot, ...], float, float, int, Slot | None, FaceRows]


def _face_target(
    provider: NativeProvider | DelegatedProvider,
    point: _Point,
    by_name: Mapping[str, float],
    n: tuple[float, ...],
) -> tuple[float, tuple[NDArray[np.float64], float] | None, str | None]:
    """An opened native point's spec target for `multiphase`, its partials and β's phase: 0.0
    at TP; β and `beta_phase` at PBETA; Y on the native datum at PH, PS (`native_target`)."""
    if point.form == "PBETA":
        return by_name["beta"], None, beta_phase(provider.face)
    if point.form == "TP":
        return 0.0, None, None
    name = "h" if point.form == "PH" else "s"
    target, d_target = native_target(
        provider, name, dict(point.spec)[name], by_name[name], n, FlashBasis(point.masses)
    )
    return target, d_target, None


def _face_solve(
    point: _Point,
    face: PhaseModelEvaluator,
    opening: tuple[FaceFlash, bytes],
    z: NDArray[np.float64],
    start: tuple[float, float],
    target: float,
    phase: str | None,
) -> tuple[tuple[Slot, ...], float, float, int, Slot | None]:
    """An opened native point away from its opening's inputs (module docstring): the opening's
    slots solved at their fixed set from `start` (P, T0), a vanished slot `SetChangedError`; a
    βP edge's by `_edge_solve`. The slots in the opening's order, T, the ln f residual, the
    iterations and the incipient slot (None but at an edge)."""
    found, opened = opening
    pressure, t0 = start
    if found.incipient is not None:  # a βP edge (W3 rulings §17.4 items 3, 4)
        return _edge_solve(point, face, found, opened, z, pressure, target)
    removals: list[tuple[str, float]] = []
    form = cast(Literal["TP", "PH", "PS", "PBETA"], point.form)
    solved, t, ln_f, iterations, removed = solve_set(
        face, found.slots, z, pressure, t0, form, target, model=phase, removals=removals
    )
    if removed:
        raise SetChangedError(
            f"{point.point_id}: {'; '.join(removed)} (the set changed)", tuple(removals)
        )
    by_phase = {s.phase: s for s in solved}
    return tuple(by_phase[s.phase] for s in found.slots), t, ln_f, iterations, None


def _refuse_vanished(
    point: _Point, signature: tuple[str, ...], amounts: Sequence[float], total: float
) -> None:
    """ADR 0064 D1's removal rule at C = 1 (F6-SAT ruling 1, item 2): a slot of the frozen pair
    below τ_β n_tot is not a slot, so the frozen set does not hold there (`SetChangedError`)."""
    removals = tuple(
        (label(family).render(), amount / total)
        for family, amount in zip(signature, amounts, strict=True)
        if amount < TAU_BETA * total
    )
    if removals:
        text = "; ".join(f"removed {name}: amount fraction {value!r}" for name, value in removals)
        raise SetChangedError(f"{point.point_id}: {text} (the set changed)", removals)


def _edge_solve(
    point: _Point,
    face: PhaseModelEvaluator,
    found: FaceFlash,
    opened: bytes,
    z: NDArray[np.float64],
    pressure: float,
    target: float,
) -> tuple[tuple[Slot, ...], float, float, int, Slot]:
    """W3 rulings §17.4 items 3, 4: an opened βP edge point at other inputs. At the opening's β
    the bulk and the incipient are solved at their fixed set in D1's ln W form; at another β the
    opened set does not apply (`SetChangedError`: the incipient would be a bulk slot)."""
    assert found.incipient is not None
    width = len(opened) // 8
    edge = struct.unpack(f"<{width}d", opened)[len(point.masses) + _spec_index(point, "beta")]
    if target != edge:
        raise SetChangedError(
            f"{point.point_id}: beta {target!r} leaves the opened edge {edge!r} (the set changed)"
        )
    solved, t, ln_f, iterations, _ = solve_set(
        face, found.slots, z, pressure, found.temperature, "PBETA", target,
        incipient=found.incipient,
    )  # fmt: skip
    by_phase = {s.phase: s for s in solved[:-1]}
    return tuple(by_phase[s.phase] for s in found.slots), t, ln_f, iterations, solved[-1]


def _face_solved(
    point: _Point,
    face: PhaseModelEvaluator,
    opening: tuple[FaceFlash, bytes],
    inputs: tuple[float, ...],
    form: Form,
    by_name: Mapping[str, float],
    aim: _Aim,
    entering: PhaseModelEvaluator | None = None,
) -> _Solved:
    """`_evaluate_face`'s solve: at the opening's inputs the opening's answer, else its set
    solved from (P, T0) (`_face_solve`); then the implicit rows there. `aim` is `_face_target`'s
    answer, `by_name` the spec values by name. Slots, T, the ln f residual, the iterations, the
    incipient slot and the rows; a `FlashError` as `DomainError`. `entering` is the face the rows
    are read on when they are to have the columns of the components at zero amount."""
    found, opened = opening
    pressure = by_name["P"]
    z = np.asarray(inputs[: len(point.masses)], dtype=float)
    target, d_target, phase = aim
    incipient = found.incipient
    try:
        if _bits(inputs) == opened:
            slots, t = found.slots, found.temperature
            ln_f, iterations = found.residual, found.iterations
        else:
            t0 = by_name["T"] if form == "TP" else found.temperature
            slots, t, ln_f, iterations, incipient = _face_solve(
                point, face, opening, z, (pressure, t0), target, phase
            )
        rows = implicit_rows(entering or face, slots, z, pressure, t, form, target, d_target,
                             phase=phase, incipient=incipient,
                             entering=entering is not None)  # fmt: skip
    except FlashError as error:
        raise DomainError(f"{point.point_id}: {error}") from error
    return slots, t, ln_f, iterations, incipient, rows


def _reactive_solved(
    point: _Point,
    provider: NativeProvider | DelegatedProvider,
    opening: tuple[FaceFlash, bytes],
    inputs: tuple[float, ...],
) -> tuple[tuple[float, ...], _Solved, ReactionRecord]:
    """The sum of the inlets, `_face_solved` of a point with a conserved basis and its record: the
    opening's answer at its inputs, else the equilibrium with the opening's phases
    (`reactive.solve_at`)."""
    found, opened = opening
    assert isinstance(found, ReactiveFace)
    try:
        at = reactive_point(provider, inputs, point.spec, point.basis, point.point_id)
        held = found if _bits(inputs) == opened else solve_at(at, found)
        if held is None:
            raise SetChangedError(f"{point.point_id}: another number of phases (the set changed)")
        rows, record = implicit_rows_at(at, held)
    except FlashError as error:
        raise DomainError(f"{point.point_id}: {error}") from error
    except FlashRefusedError as error:
        named = ", ".join(str(value) for value in error.coded.params.values())
        raise DomainError(f"{point.point_id}: {error.coded.code}({named})") from error
    n = tuple(float(a) for a in at.amounts.feed)
    solved = (held.slots, held.temperature, held.residual, held.iterations, None, rows)
    return n, solved, record


def _slot_outputs(read: _FaceRead, k: int, slot: Slot, acc: _FaceAcc) -> None:
    """One slot of `_evaluate_face` (slot `k` of the solved set): its provider read at its root,
    its amounts and amount rows, then each output it serves, the channels first, into `acc`."""
    provider, point, t, pressure = read.provider, read.point, read.t, read.pressure
    rows, order, d_t, is_p = read.rows, read.order, read.d_t, read.is_p
    count = len(point.masses)
    family = slot.phase.family
    head = slot.phase.ordinal == 1
    pool = read.members[family] > 1
    items = sorted(
        {*point.channels}
        | _items(point.outputs, "")
        | (_items(point.outputs, family) if head or pool else set())
    )
    result = provider.evaluate_root(slot.model, t, pressure, slot.n, items, slot.root)
    if isinstance(result, str):
        raise DomainError(f"{point.point_id}: {slot.phase.render()}: {result}")
    d_n = [[float(rows.amounts[k, c, j]) for j in order] for c in range(count)]
    held = carries(provider.face, slot.model)
    acc.phase_amounts.append(tuple(float(a) for a in slot.n))
    acc.phase_rows.append(tuple(tuple(r) for r in d_n))
    amount = f"{family}.n"
    extra = ((amount, None),) if pool and amount not in point.outputs else ()
    for output, channel in (*point.slot_reads(family, acc.channels), *extra):
        mixture = output in ("enthalpy_flow", "entropy_flow")
        named = (head or pool) and output.startswith(f"{family}.")
        if not (channel is not None or mixture or named):
            continue
        partials = output_partials(provider, output, family, result, slot.n, t)
        partials = _entering_partials(partials, output, read.absent, d_n)
        y, row = partials[0], _chained(partials, held, d_n, d_t, is_p)
        _add_output(acc, family, output, channel, mixture, pool, y, row, read.width)


def _add_output(
    acc: _FaceAcc,
    family: str,
    output: str,
    channel: _Channel | None,
    mixture: bool,
    pool: bool,
    y: float,
    row: list[float],
    width: int,
) -> None:
    """One slot output of `_evaluate_face` into `acc`: a channel's value and row, a pooled family's
    member partials, a named output's value and row, or a mixture output's sum."""
    if channel is not None:
        channel.append((y, tuple(row)))
    elif not mixture and pool:
        acc.pooled.setdefault(family, {}).setdefault(output, []).append((y, tuple(row)))
    elif not mixture:
        acc.values[output] = (y, tuple(row))
    else:
        _summed(acc.sums, output, y, row, width)


def _summed(
    sums: dict[str, list[float]], output: str, y: float, row: list[float], width: int
) -> None:
    """A mixture output's running sum (value, then its row), from +0.0 in slot order."""
    total = sums.setdefault(output, [0.0] * (width + 1))
    total[0] += y
    for j in range(width):
        total[j + 1] += row[j]


def _incipient_rows(
    read: _FaceRead,
    values: dict[str, tuple[float, tuple[float, ...]]],
    slots: Sequence[Slot],
    incipient: Slot,
    state: tuple[float, float, NDArray[np.float64], float],
    column: int,
) -> None:
    """W3 rulings §17.4 item 3: a served edge's incipient as a member of its family with amount
    +0.0 and amount row s n W in the β column (s = +1 at β_b = 0, −1 at 1; n = Σ z; `state` is
    (T, P, z, β_b)), `_pooled`'s
    algebra with n_k = 0, so that the family's Σ n_p h_p has the one-sided β column: `<family>.n`
    += s n ΣW, an intensive `<family>.o` += s n ΣW (o_inc − o_f) / n_f, a mixture output += s n
    y(W), the incipient's values on the convention at (T, P, W, its root). Values unchanged.
    `read` gives the provider and the point."""
    provider, point = read.provider, read.point
    t, pressure, z, edge = state
    family = incipient.phase.family
    items = sorted({"h"} | _items(point.outputs, "") | _items(point.outputs, family))
    result = provider.evaluate_root(incipient.model, t, pressure, incipient.n, items,
                                    incipient.root)  # fmt: skip
    if isinstance(result, str):
        raise DomainError(f"{point.point_id}: the incipient {family}: {result}")
    sign = 1.0 if edge == 0.0 else -1.0
    n_total = float(z.sum())
    n_f = _family_amount(slots, family)
    amount = sign * n_total * _sum(incipient.n)
    for output in point.outputs:
        mixture = output in _EXTENSIVE
        if output not in values or not (mixture or output.startswith(f"{family}.")):
            continue
        value, row = values[output]
        if output == f"{family}.n":
            d = amount
        else:
            y = output_partials(provider, output, family, result, incipient.n, t)[0]
            d = sign * n_total * y if mixture else amount * (y - value) / n_f
        values[output] = (value, tuple(r + d if j == column else r for j, r in enumerate(row)))


def _two_phase_outputs(
    case: _TwoPhase,
    family: str,
    found: Any,
    own: tuple[float, ...],
    amount_row: tuple[float, ...],
    whole: tuple[float, ...] | None = None,
) -> None:
    """One family of `_evaluate_two_phase` (`found` its state at `own`): the channels first,
    then each mixture output and each `<family>.` output, by its partials chained through the
    family's amount row and the T row, into `case`. `whole` (a βP point's empty family, F6GAP
    rulings §2.2): `found` is at the whole amount, which its molar outputs read (E1); its
    amount and extensive outputs read `own` (+0.0), the extensive values normalised to +0.0 (E2).
    Each row is `_chained_row`'s (on a βP point, here only the saturated-β route, a molar o_p's
    row has no amount term: F6GAP rulings A4 §12.2)."""
    provider, solution, index = case.provider, case.solution, case.index
    temperature = solution.temperature
    for output, channel in case.point.slot_reads(family, case.channels):
        flow = output in ("enthalpy_flow", "entropy_flow")
        if flow or output.startswith(f"{family}."):
            at = own if whole is None or flow or output == f"{family}.n" else whole
            y, y_t, y_p, y_n = output_partials(provider, output, family, found, at, temperature)
            if whole is not None and flow:
                y += 0.0  # E2: n_p o_p of an empty family is +0.0 (ADR 0001 D1.5)
            row = _chained_row(case, output, family, amount_row, (y_t, y_p, y_n[index]))
            if channel is not None:
                channel.append((y, tuple(row)))
            elif "." in output:
                case.values[output] = (y, tuple(row))
            else:
                _summed(case.sums, output, y, row, case.width)


def _chained_row(
    case: _TwoPhase,
    output: str,
    family: str,
    amount_row: tuple[float, ...],
    partials: tuple[float, float, float],
) -> list[float]:
    """`output`'s row in `_two_phase_outputs`: its partials (o_T, o_P, o_n) chained through the
    T row, P and the family's amount row; on a βP point a molar o_p's row omits the amount term
    (F6GAP rulings A4 §12.2): at C = 1 ∂o_p/∂n_p is identically 0 and T depends on P alone, so
    its n and β entries are o_T · (+0.0) + 0.0 = +0.0 bitwise and its P entry is unchanged."""
    y_t, y_p, y_n = partials
    t_row, is_p, width = case.solution.temperature_row, case.is_p, case.width
    flow = output in ("enthalpy_flow", "entropy_flow")
    if case.point.form == "PBETA" and not flow and output != f"{family}.n":
        return [y_t * t_row[j] + (y_p if is_p[j] else 0.0) for j in range(width)]
    return [y_n * amount_row[j] + y_t * t_row[j] + (y_p if is_p[j] else 0.0) for j in range(width)]


def _native_targets(call: _Native) -> tuple[list[float], list[int], list[float]]:
    """`_evaluate_native`'s spec targets on the convention (+0.0 at a TP point), and its PH and PS
    points in order with each target less the datum shift of its amounts (the Newton offsets)."""
    provider, points, n = call.provider, call.points, call.n
    targets = [0.0] * len(points)
    description = provider.describe_method()
    active: list[int] = []
    offsets: list[float] = []
    for k, (p, spec) in enumerate(zip(points, call.specs, strict=True)):
        if p.form == "TP":
            continue
        name = "h" if p.form == "PH" else "s"
        mass = _sum([m * a for m, a in zip(p.masses, n[k], strict=True)])
        targets[k], _ = spec_target(dict(p.spec)[name], spec[name], tuple(n[k]), p.masses, mass)
        deltas = description.shifts if name == "h" else description.entropy_shifts
        shift = _sum(
            [
                a * deltas.get(c, 0.0)
                for a, c in zip(n[k], provider.describe().components, strict=True)
            ]
        )
        active.append(k)
        offsets.append(targets[k] - shift)
    return targets, active, offsets


def _native_temperatures(call: _Native, active: list[int], offsets: list[float]) -> None:
    """`_evaluate_native`'s Newton on T for the points `active` (`offsets` their targets less the
    shift), each stepped alone; writes `call.temperature` and `call.iterations` in place."""
    provider, points, phase, n = call.provider, call.points, call.phase, call.n
    temperature, pressure, box, iterations = (
        call.temperature,
        call.pressure,
        call.box,
        call.iterations,
    )
    names = ["h" if points[k].form == "PH" else "s" for k in active]
    index = np.array(active, dtype=int)
    offset = np.array(offsets)
    is_h = np.array([name == "h" for name in names], dtype=bool)
    for step_count in range(1, 51):
        if not len(index):
            break
        values = provider.face.evaluate(phase, temperature[index], pressure[index], n[index])
        largest = values.present.sum(axis=0) - 1
        columns = np.arange(len(index))
        value = np.where(is_h, values.h.value[largest, columns], values.s.value[largest, columns])
        slope = np.where(is_h, values.h.d_t[largest, columns], values.s.d_t[largest, columns])
        total = n[index].sum(axis=1)
        step = (total * value - offset) / (total * slope)
        moved = temperature[index] - step
        bad = ~np.isfinite(moved) | (moved < box[0]) | (moved > box[1])
        if np.any(bad):
            first = int(np.argmax(bad))
            raise DomainError(
                f"{points[int(index[first])].point_id}: the T step left the method's box "
                f"{box} ({float(moved[first])!r})"
            )
        temperature[index] = moved
        iterations[index] = step_count
        done = np.abs(step) <= 1e-13 * moved
        index, offset, is_h = index[~done], offset[~done], is_h[~done]
    if len(index):
        raise DomainError(f"{points[int(index[0])].point_id}: no convergence in 50 T steps")


def _family_amount(slots: Sequence[Slot], family: str) -> float:
    """Σ n over the slots of `family`, from +0.0 in slot order (`_incipient_rows`' n_f)."""
    n_f = 0.0
    for slot in slots:
        if slot.phase.family == family:
            n_f += _sum(slot.n)
    return n_f


def _spec_index(point: _Point, name: str) -> int:
    return [quantity for quantity, _ in point.spec].index(name)


#: The records of a dormant point's opening (no flash ran).
_DORMANT_RECORDS: Final = ("dormant_point",)
#: A dormant point's stability answer: no active phase, so no trial and no witness.
_DORMANT_STABILITY: Final = StabilityReport(None, None, 0.0, "", "dormant", False, "zero_flow")


def _plain_flash(
    point: _Point,
    provider: ComposedProvider,
    inputs: tuple[float, ...],
    basis: FlashBasis,
    context: EvaluationContext,
) -> EquilibriumResult:
    """`phase.flash` of a point neither the native nor the delegated path takes. The flash reads
    each outlet's `v`, so on a method without it the failure is the typed refusal X10G.C15 pins
    for the pump (FINDING W3-S3-F1), not the method's `unknown_property`."""
    try:
        return flash(inputs, point.spec, "method", provider, basis, context)
    except FlashError as error:
        if "v" not in provider.describe().properties:
            construct = f"property:v:{point.composition.method}"
            raise _refusal(construct, FACE_FOUNDATION) from error
        raise


def _point_form(
    point_id: str,
    inputs: StateInputs,
    components: tuple[str, ...],
    spec: tuple[tuple[str, str], tuple[str, str]],
    formulation: str,
    reacting: bool,
) -> tuple[str, list[str]]:
    """`state_point`'s specification checks, in order: one amount per component, each spec
    quantity's kind, a pair SL-08 builds, the procedural formulation. The form and the
    spec's quantities."""
    if len(inputs.inlets) != 1 and not reacting:
        raise ValueError(f"{point_id}: only a point with a conserved basis takes several inlets")
    for inlet in inputs.inlets:
        if len(inlet) != len(components):
            raise ValueError(f"{point_id}: {len(inlet)} amounts for {components}")
    names = [name for name, _ in spec]
    for name, kind in spec:
        if kind not in SPEC_KINDS.get(name, frozenset()):
            raise ValueError(f"{point_id}: {name} cannot carry the kind {kind!r}")
    form = SPECS.get(frozenset(names))
    if form is None or len(set(names)) != 2:
        raise _refusal(f"state_point_spec:{'/'.join(names)}", FACE_FOUNDATION)
    if formulation != "procedural":
        raise _refusal(f"state_point_formulation:{formulation}", FACE_FOUNDATION)
    return form, names


def _point_families(
    point_id: str,
    composition: Composition,
    phases: PhasePolicy,
    discovered: bool,
    phase_models: set[str],
) -> tuple[str, ...]:
    """`state_point`'s candidate families: a `candidates: "method"` point's (equilibrium mode;
    the method's candidates in canonical order), else its one declared phase, which the
    method must model."""
    provider = composition.provider
    if discovered:
        if phases.mode != "equilibrium":
            raise ValueError(f'{point_id}: candidates "method" take the mode equilibrium')
        try:
            families = tuple(p.family for p in candidates_of(provider))
        except FlashRefusedError as error:
            raise StatePointRefusedError(error.coded) from error
    elif phases.mode != "fixed" or len(phases.candidates) != 1:
        raise _refusal("state_point_phases:discovery", DISCOVERY_FOUNDATION)
    else:
        families = tuple(phases.candidates)
        if families[0] not in phase_models:
            raise ValueError(f"{point_id}: {composition.method} has no {families[0]} phase model")
    return families


def _point_outputs(
    point_id: str, outputs: OutputRequest, families: tuple[str, ...]
) -> tuple[str, ...]:
    """`state_point`'s requested outputs: the mixture outputs, then each family's per-phase
    outputs; a name outside `MIXTURE_OUTPUTS` or `PHASE_OUTPUTS` is a `ValueError`."""
    requested = tuple(outputs.mixture) + tuple(
        f"{family}.{i}" for family in families for i in outputs.per_phase
    )
    unknown = [o for o in outputs.mixture if o not in MIXTURE_OUTPUTS] + [
        i for i in outputs.per_phase if i not in PHASE_OUTPUTS
    ]
    if unknown:
        raise ValueError(f"{point_id}: unknown outputs {unknown}")
    return requested


def _refusal(construct: str, foundation: str) -> StatePointRefusedError:
    return StatePointRefusedError(
        Coded("construct_unavailable", {"construct": construct, "foundation": foundation})
    )


def _delegate(composition: Composition) -> Delegate:
    from openflowsheet.methods.compose import _factory  # noqa: PLC0415 - import cycle
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    return _factory(default_registry().resolve("property_method", composition.method))


def _pooled(
    amount: str, found: Mapping[str, list[tuple[float, tuple[float, ...]]]], width: int
) -> dict[str, tuple[float, tuple[float, ...]]]:
    """A family's pooled outputs over its k >= 2 members (module docstring; LINE07-X08 round 2,
    ruling 1): from `found`, each output's member values and rows in signature order, `amount`
    (`<family>.n`) among them. Every sum starts from +0.0 and runs in signature order."""
    amounts = found[amount]
    n_f = 0.0
    r_n = [0.0] * width
    for n_k, row in amounts:
        n_f += n_k
        for j in range(width):
            r_n[j] += row[j]
    pooled = {amount: (n_f, tuple(r_n))}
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
        pooled[output] = (o_f, tuple((r_a[j] - o_f * r_n[j]) / n_f for j in range(width)))
    return pooled


def _items(outputs: tuple[str, ...], phase: str) -> set[str]:
    """The provider items `outputs` read at `phase` (a phase's amount `n` reads none)."""
    items: set[str] = set()
    for output in outputs:
        if output == "enthalpy_flow":
            items.add("h")
        elif output == "entropy_flow":
            items.add("s")
        elif output.startswith(f"{phase}.") and output != f"{phase}.n":
            items.add(output.split(".", 1)[1])
    return items


def _total(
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
