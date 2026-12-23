"""Convention, anchors, bridges and shifts (ADR 0063 D4; foundation rulings Q2.R1-R10), F4-WO3.

A composition on `ELEMENTAL-ref-v1` fixes, per component c, the constants that move its method's
native enthalpy and entropy onto the elemental convention:

1. the anchor a is the record's `anchor_phase`, never a method's choice; `null` is refused
   `anchor_undetermined(<c>)`;
2. the method's native value h^m_c(a; T°, P°), s^m_c, of pure c at T° = the double nearest
   298.15 K and P° = 1e5 Pa, through its guard and domain (Q2.R9 (c)); `ig` is the method's
   ideal-gas state (Q2.R9 (b)); a refusal there refuses the method for c,
   `anchor_unavailable(<m>, <c>, <a>)` with the method's own reason code as the cause;
3. a method that cannot evaluate a at all is bridged (Q2.R8) to the first phase φ it evaluates for
   which the record gives Δ_aφ h° (a `transitions` entry from a to φ, else the difference of the
   formation entries in φ and a), recorded `anchor_bridged(<m>, <c>, <a>-><φ>)`; with no datum it
   is refused `anchor_unavailable(<m>, <c>, <a>)`;
4. Δ_{m,c} = Δf h°_c(a) (+ Δ_aφ h°_c) − h^m_c, with Q2.R4's datum Δf h° = 0 when the record gives
   no formation data;
5. for a method providing `s`, Δˢ_{m,c} = s°_c(a) (+ Δ_aφ s°_c) − s^m_c (Q2.R10): s°_c(a) is the
   anchor-phase formation entry's `s`, else s°_c(φ) − Δ_aφ s°_c from another phase's entry and a
   transition, else 0 with the notice `entropy_datum(<c>)`. A bridge without Δ_aφ s° gives no S
   shift for c; its s and g are refused `anchor_unavailable(<m>, <c>, <a>)`, cause
   `entropy_bridge_missing`. A method without `s` gets no S shift at all.

On a native convention (Q2.R5) no shift is computed and only a method whose native convention it
is is admitted (`convention_mismatch(<m>, <convention>)`). `ELEMENTAL-ref-v1` is never taken as
native: a method that names it as its own still gets its constants from the records, so the claim
is computed, not believed (review F4 S-1 (a)).

**Application** (D4) is extensive, in fixed component order and without fma: Ḣ = n_tot·h_native,
then Ḣ = Ḣ + n_c·Δ_{m,c} for each c (`shift_flow`); T and P derivatives stay native, ∂/∂n_c gains
Δ_{m,c} (`shift_derivatives`). The sum is normalised to `+0.0` at dormancy (Q2.A7).

Records are read as plain mappings; this module imports nothing from `records` or `registry`
beyond `registry.tokens`, so the composed methods' import closures stay narrow (DECISION
F4-WO2-2).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Final, Literal, Protocol

from openflowsheet.registry.tokens import Coded

__all__ = [
    "ELEMENTAL",
    "P_STD",
    "T_STD",
    "AnchorEvaluator",
    "AnchorValue",
    "ConventionRefusedError",
    "Shifts",
    "bridge_delta",
    "cause_of",
    "check_reaction",
    "native_shifts",
    "shift_flow",
    "shift_derivatives",
    "shifts",
]

#: Q2.R1: the default convention, and the only one a method can be shifted to.
ELEMENTAL: Final = "ELEMENTAL-ref-v1"
#: Q2.R1: T°, the double nearest 298.15 K.
T_STD: Final = 298.15
#: Q2.R1: P°, Pa.
P_STD: Final = 1.0e5
#: Q2.R10 (a): the cause of a bridged component's refused s and g.
ENTROPY_BRIDGE_MISSING: Final = "entropy_bridge_missing"

Record = Mapping[str, Any]


class ConventionRefusedError(Exception):
    """A typed refusal of a convention: `anchor_undetermined`, `anchor_unavailable`,
    `convention_mismatch` or `component_not_reaction_consistent`."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(coded.code)
        self.coded = coded


@dataclass(frozen=True, slots=True)
class AnchorValue:
    """A method's native value of pure c in one phase at (T°, P°): h, J/mol (per unit of the
    component's amount basis), and s, or `None` for a method without `s`."""

    h: float
    s: float | None


class AnchorEvaluator(Protocol):
    """What a composed method gives the convention (D4 step 2)."""

    @property
    def method(self) -> str:
        """The composed method's id, as the refusals name it."""
        ...

    @property
    def native_convention(self) -> str: ...

    @property
    def provides_entropy(self) -> bool: ...

    def phases(self, component: str) -> tuple[str, ...]:
        """The anchor phases (`ig`, `aq`, `l`, `s:<form>`) the method evaluates c in, in the
        order it prefers them as a bridge's φ."""
        ...

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        """The native value of pure c in `phase` at (T°, P°), or the refusal message
        (`<reason code>: <text>`) of the method's guard or domain."""
        ...


@dataclass(frozen=True, slots=True)
class Shifts:
    """The constants of one composition on its convention (D4)."""

    convention: str
    #: Δ_{m,c} by component, in substream order (empty on a native convention).
    enthalpy: Mapping[str, float]
    #: Δˢ_{m,c} by component; a component without an S shift is absent.
    entropy: Mapping[str, float]
    #: The anchor phase of each component (empty on a native convention).
    anchors: Mapping[str, str]
    #: The phase the native value was taken in (the anchor, or a bridge's φ) and that value.
    native: Mapping[str, tuple[str, AnchorValue]]
    #: `anchor_bridged(<m>, <c>, <a>-><φ>)`, in substream order.
    bridges: tuple[Coded, ...] = ()
    #: `entropy_datum(<c>)`, in substream order.
    notices: tuple[Coded, ...] = ()
    #: c -> `anchor_unavailable(<m>, <c>, <a>, cause: entropy_bridge_missing)` for s and g.
    entropy_refused: Mapping[str, Coded] = field(default_factory=dict)


def native_shifts(convention: str) -> Shifts:
    """A composition on its native convention: no constants (Q2.R5)."""
    empty: Mapping[str, Any] = MappingProxyType({})
    return Shifts(convention, empty, empty, empty, empty)


def _own_shifts(evaluator: AnchorEvaluator, convention: str) -> Shifts:
    """No constants on `convention` when it is the method's own (Q2.R5), else refused."""
    if convention != evaluator.native_convention:
        raise ConventionRefusedError(
            Coded("convention_mismatch", {"method": evaluator.method, "convention": convention})
        )
    return native_shifts(convention)


def cause_of(message: str) -> str:
    """The reason code of a refusal message `<code>: <text>` (the method's own, Q2.R9 (c))."""
    return message.split(":", 1)[0].strip()


def shifts(
    evaluator: AnchorEvaluator, convention: str, components: Sequence[tuple[str, Record]]
) -> Shifts:
    """D4's constants of `evaluator`'s method for `components` ((id, record) in substream order)
    on `convention`. Raises `ConventionRefusedError`."""
    method = evaluator.method
    if convention != ELEMENTAL:
        return _own_shifts(evaluator, convention)
    enthalpy: dict[str, float] = {}
    entropy: dict[str, float] = {}
    anchors: dict[str, str] = {}
    native: dict[str, tuple[str, AnchorValue]] = {}
    bridges: list[Coded] = []
    notices: list[Coded] = []
    refused: dict[str, Coded] = {}
    for component, record in components:
        anchor = record.get("anchor_phase")
        if anchor is None:
            raise ConventionRefusedError(Coded("anchor_undetermined", {"component": component}))
        anchors[component] = anchor
        phase, bridge = _evaluated_phase(evaluator, component, record, anchor)
        value = evaluator.evaluate(component, phase)
        if isinstance(value, str):
            raise ConventionRefusedError(
                _unavailable(method, component, anchor, cause=cause_of(value))
            )
        native[component] = (phase, value)
        formation_h, formation_s = _formation(record, anchor)
        if bridge is None:
            enthalpy[component] = formation_h - value.h
        else:
            enthalpy[component] = formation_h + bridge[0] - value.h
            bridges.append(
                Coded(
                    "anchor_bridged",
                    {
                        "method": method,
                        "component": component,
                        "bridge": f"{anchor}->{phase}",
                        "datum": _datum_name(record, anchor, phase),
                    },
                )
            )
        if not evaluator.provides_entropy or value.s is None:
            continue
        if formation_s is None:
            formation_s = _entropy_by_transition(record, anchor)
        if formation_s is None:
            notices.append(Coded("entropy_datum", {"component": component}))
            formation_s = 0.0
        if bridge is None:
            entropy[component] = formation_s - value.s
        elif bridge[1] is None:
            refused[component] = _unavailable(
                method, component, anchor, cause=ENTROPY_BRIDGE_MISSING
            )
        else:
            entropy[component] = formation_s + bridge[1] - value.s
    return Shifts(
        convention,
        MappingProxyType(enthalpy),
        MappingProxyType(entropy),
        MappingProxyType(anchors),
        MappingProxyType(native),
        tuple(bridges),
        tuple(notices),
        MappingProxyType(refused),
    )


def shift_flow(native_flow: float, amounts: Sequence[float], deltas: Sequence[float]) -> float:
    """D4's application: `native_flow` (n_tot·h_native, or S likewise) plus n_c·Δ_c in component
    order, one rounding per product and per sum (no fma), normalised to `+0.0` (Q2.A7)."""
    total = native_flow
    for amount, delta in zip(amounts, deltas, strict=True):
        total = total + amount * delta
    return total + 0.0


def shift_derivatives(native: Mapping[str, float], deltas: Mapping[str, float]) -> dict[str, float]:
    """The derivatives of the shifted flow from the native ones (keyed `T`, `P`, `n_<c>`):
    ∂/∂n_c gains Δ_c; T, P and every other input are copied unchanged (Q2.R3)."""
    return {
        key: value + deltas[key[2:]] if key.startswith("n_") and key[2:] in deltas else value
        for key, value in native.items()
    }


def bridge_delta(record: Record, anchor: str, phase: str, other: AnchorEvaluator) -> float | None:
    """Q2.R8's δ = Δ_aφ h°_c − (h^{m′}_c(φ) − h^{m′}_c(a))(T°, P°) beside a method m′ that evaluates
    c in both phases; `None` when the record gives no datum or m′ refuses either phase."""
    component = record["id"]
    datum = _transition(record, anchor, phase)
    in_phase, in_anchor = other.evaluate(component, phase), other.evaluate(component, anchor)
    if datum is None or isinstance(in_phase, str) or isinstance(in_anchor, str):
        return None
    return datum[0] - (in_phase.h - in_anchor.h)


def check_reaction(
    records: Mapping[str, Record], coefficients: Mapping[str, float], reads: Literal["h", "g"]
) -> None:
    """Q2.R4, Q2.R10 (c): a reaction whose quantity reads h (an energy balance) needs Δf h° of
    every component with a non-zero coefficient; one that reads s or g (Δr s, Δr g, K or an
    affinity from g, a free-n Gibbs minimisation) also needs s°. Raises `ConventionRefusedError`
    `component_not_reaction_consistent(<c>)` for the first component, in `coefficients` order,
    that lacks them; an inert (coefficient 0) is admitted."""
    for component, nu in coefficients.items():
        if nu == 0.0:
            continue
        record = records[component]
        anchor = record.get("anchor_phase")
        entry = None if anchor is None else _formation_entry(record, anchor)
        consistent = entry is not None
        if entry is not None and reads == "g":
            consistent = entry.get("s") is not None or (
                _entropy_by_transition(record, entry["phase"]) is not None
            )
        if not consistent:
            raise ConventionRefusedError(
                Coded("component_not_reaction_consistent", {"component": component})
            )


# -- the record's data ---------------------------------------------------------------------------


def _unavailable(method: str, component: str, phase: str, *, cause: str | None) -> Coded:
    params: dict[str, Any] = {"method": method, "component": component, "phase": phase}
    if cause is not None:
        params["cause"] = cause
    return Coded("anchor_unavailable", params)


def _evaluated_phase(
    evaluator: AnchorEvaluator, component: str, record: Record, anchor: str
) -> tuple[str, tuple[float, float | None] | None]:
    """The phase the method is evaluated in: the anchor, else a bridge's φ with its datum
    (Δ_aφ h°, Δ_aφ s° or `None`). Raises `anchor_unavailable` with no bridge datum."""
    phases = evaluator.phases(component)
    if anchor in phases:
        return anchor, None
    for phase in phases:
        datum = _transition(record, anchor, phase)
        if datum is not None:
            return phase, datum
    raise ConventionRefusedError(_unavailable(evaluator.method, component, anchor, cause=None))


def _value(quantity: Mapping[str, Any] | None) -> float | None:
    return None if quantity is None else float(quantity["value"])


def _formation_entry(record: Record, phase: str) -> Mapping[str, Any] | None:
    for entry in record.get("formation") or ():
        if entry["phase"] == phase:
            found: Mapping[str, Any] = entry
            return found
    return None


def _formation(record: Record, anchor: str) -> tuple[float, float | None]:
    """(Δf h°_c(a), s°_c(a) or `None`); Q2.R4's datum (0, s° absent) without formation data."""
    entry = _formation_entry(record, anchor)
    if entry is None:
        if record.get("formation"):
            raise ValueError(f"{record.get('id')}: formation data but none in anchor {anchor}")
        return 0.0, None
    h = _value(entry["h"])
    assert h is not None
    return h, _value(entry.get("s"))


def _transition(record: Record, anchor: str, phase: str) -> tuple[float, float | None] | None:
    """Q2.R8's datum (Δ_aφ h°, Δ_aφ s° or `None`): a `transitions` entry from a to φ, else the
    difference of the formation entries in φ and a."""
    for entry in record.get("transitions") or ():
        if entry["from"] == anchor and entry["to"] == phase:
            h = _value(entry["h"])
            assert h is not None
            return h, _value(entry.get("s"))
    to, at = _formation_entry(record, phase), _formation_entry(record, anchor)
    if to is None or at is None:
        return None
    h_to, h_at = _value(to["h"]), _value(at["h"])
    s_to, s_at = _value(to.get("s")), _value(at.get("s"))
    assert h_to is not None and h_at is not None
    return h_to - h_at, None if s_to is None or s_at is None else s_to - s_at


def _datum_name(record: Record, anchor: str, phase: str) -> str:
    """The provenance of Q2.R8's datum: the transition entry, or both formation entries."""
    for entry in record.get("transitions") or ():
        if entry["from"] == anchor and entry["to"] == phase:
            return f"transitions[{anchor}->{phase}]"
    return f"formation[{phase}] - formation[{anchor}]"


def _entropy_by_transition(record: Record, anchor: str) -> float | None:
    """Q2.R10 (a): s°_c(φ) − Δ_aφ s°_c from another phase's formation entry with s° and a
    transition entry from a to φ with its entropy part."""
    for entry in record.get("formation") or ():
        s = _value(entry.get("s"))
        if entry["phase"] == anchor or s is None:
            continue
        for transition in record.get("transitions") or ():
            if transition["from"] == anchor and transition["to"] == entry["phase"]:
                delta = _value(transition.get("s"))
                if delta is not None:
                    return s - delta
    return None
