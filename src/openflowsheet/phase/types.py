"""The phase service's types (ADR 0064 D1): specs, outlets, the equilibrium result, stability.

A spec is two (quantity, kind) pairs as `material.model` takes them: TP (`T`, `P`), PH (`h` with
`specific_enthalpy`, `molar_enthalpy` or `enthalpy_flow`, and `P`) and PS (`s` likewise). The
inputs are the amounts in the method's component order, then the two spec values in spec order;
every derivative row below is over those inputs in that order.

**Derivatives** (D1's implicit-function theorem on the converged system): `temperature_row` is
dT/d(inputs) and `amount_rows[p]` is d n_p,tot/d(inputs) for each active phase p, in signature
order. At C = 1 a phase's amount is its one component's amount.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Literal

from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.reaction.structure import ReactingSystem
from openflowsheet.registry.tokens import Coded

__all__ = [
    "CLAIM_EXACT",
    "SPECS",
    "EquilibriumResult",
    "FlashBasis",
    "FlashError",
    "FlashRefusedError",
    "Incipient",
    "PhaseOutlet",
    "ReactionRecord",
    "Spec",
    "StabilityReport",
    "spec_form",
]

#: The spec pairs this service solves (D-S3); TV, PBETA and TBETA are F5-WO1's widening. PBETA
#: (β, P) is a native method's only (`phase.flash.native_flash`; W3 rulings §17.4).
SPECS: Final[dict[frozenset[str], Literal["TP", "PH", "PS", "PBETA"]]] = {
    frozenset({"T", "P"}): "TP",
    frozenset({"h", "P"}): "PH",
    frozenset({"s", "P"}): "PS",
    frozenset({"beta", "P"}): "PBETA",
}
#: The claim of the scalar test at C = 1 (ADR 0064 D2: one-component candidates, claim `exact`).
CLAIM_EXACT: Final = "exact"

type Spec = tuple[tuple[str, str], tuple[str, str]]


def spec_form(spec: Spec) -> Literal["TP", "PH", "PS", "PBETA"] | None:
    """`TP`, `PH`, `PS` or `PBETA`, or `None` for a pair this service does not solve."""
    names = [name for name, _ in spec]
    if len(set(names)) != 2:
        return None
    return SPECS.get(frozenset(names))


class FlashRefusedError(Exception):
    """A typed refusal of a flash this service does not build (`construct_unavailable`)."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(coded.code)
        self.coded = coded

    @classmethod
    def of(cls, code: str, **params: str) -> FlashRefusedError:
        """The refusal of the catalogued `code` with `params`."""
        return cls(Coded(code, params))


class FlashError(Exception):
    """The flash could not be evaluated at this state (the method's refusal, or a solve that did
    not converge); `message` says which."""


@dataclass(frozen=True, slots=True)
class FlashBasis:
    """The amounts' basis: component amounts (the slice's one basis) and each component's molar
    mass in kg/mol, which the `specific_*` kinds read. With `reacting` the point conserves that
    system's rows instead of the components (ADR 0082 D2, `phase/reactive.py`): it is at chemical
    equilibrium, and its inputs may hold several inlets' amounts."""

    molar_masses: tuple[float, ...]
    reacting: ReactingSystem | None = None


@dataclass(frozen=True, slots=True)
class PhaseOutlet:
    """One active phase (D1): its amounts per component, T, P and specific volume v̂ (m³/kg).
    `character` is FLUID's (`single`); VAPOR and LIQUID carry none."""

    phase: PhaseId
    n: tuple[float, ...]
    T: float
    P: float
    v: float
    character: str | None = None
    #: The identification rule's scalar q (pi, q* = 1) behind `character` (Q4.R9, R13: the
    #: routing's `near_threshold`); out of the repr and the comparison (DECISION F6-W4b2-2).
    q: float | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class Incipient:
    """Q5.R8's tracked W_p of the next inactive slot `phase` of `model` (ADR 0064 D5; Q5.R7: the
    incipient composition, kept in the stability record). `kind` is `trial` (W continued by one
    local Newton solve per evaluation), `pure` (a pure solid or a one-component confined slot:
    ι = its scalar tm*) or `composition_free_k` (ι_V = 1 − Σ z_i K_i, ι_L = 1 − Σ z_i/K_i). `w`
    holds the unnormalised trial amounts (empty when the opening's trials reached none), `iota`
    ι_p = tm*(W_p), `None` when untracked, and `reason` why it is (empty when defined)."""

    phase: PhaseId
    model: str
    kind: Literal["trial", "pure", "composition_free_k"]
    w: tuple[float, ...]
    root: int
    iota: float | None
    reason: str = ""


@dataclass(frozen=True, slots=True)
class StabilityReport:
    """D1's stability answer at C = 1 (the scalar test).

    `tm_min` is the least tm* = ln f_trial − ln f_active over the inactive candidates the method
    answers at (T, P) (`None` when it answers none), `witness` the candidate attaining a negative
    one. `active_tm_max` is max |ln f_p − ln f_1| over the active phases taken as trials (O-2).
    `unanswered` lists the candidates the method refuses at (T, P) with its reason (outside the
    legacy guard a metastable phase is refused, which is its admissibility decision, Q5.R5)."""

    tm_min: float | None
    witness: PhaseId | None
    active_tm_max: float
    trial_set: str
    claim: str
    near_threshold: bool
    reason: str
    unanswered: tuple[tuple[PhaseId, str], ...] = ()
    #: D5's tracked W_p of each next inactive slot at this state (C > 1 native points; else
    #: empty).
    incipient: tuple[Incipient, ...] = ()


@dataclass(frozen=True, slots=True)
class ReactionRecord:
    """The kernel's evidence at a point with a conserved basis (ADR 0082): the basis species, σ of
    X13-spec 2.4, whether G left the number of phases to the stability test (not the stability
    report's `near_threshold`, which speaks of tm), and the species whose amount underflowed."""

    basis_species: tuple[str, ...]
    accuracy: float
    near_threshold: bool
    underflowed: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class EquilibriumResult:
    """The flash's answer (D1): the active phases in signature order, the signature, the
    stability report and the records; the solved T with dT/d(inputs) and each active phase's
    d n_p/d(inputs); the spec row's residual at the answer (W, W/K, or K for TP) and the
    iterations of the π = 1 solve (0 at π = 2 and for TP)."""

    phases: tuple[PhaseOutlet, ...]
    signature: PhaseSet
    stability: StabilityReport
    records: tuple[str, ...]
    temperature: float
    temperature_row: tuple[float, ...]
    amount_rows: tuple[tuple[float, ...], ...]
    residual: float
    iterations: int
    route: Literal["tp_flash", "one_phase", "saturation", "fixed_set"]
    #: At a point with a conserved basis; `None` at any other.
    reaction: ReactionRecord | None = field(default=None, repr=False)

    def fraction(self, phase: PhaseId) -> float:
        """n_p/n of `phase` (+0.0 when it is not active)."""
        total = 0.0
        for outlet in self.phases:
            for amount in outlet.n:
                total += amount
        for outlet in self.phases:
            if outlet.phase == phase:
                found = 0.0
                for amount in outlet.n:
                    found += amount
                return found / total
        return 0.0
