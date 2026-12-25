"""The verifier's checks of a reactor at chemical equilibrium (X13-spec section 4, V1 to V3).

    law = conserved_law("elements", names, records, ())       # A, exact, from the records
    checks = equilibrium_checks("R", law, feeds, mixture)

An independent implementation: it imports nothing of `openflowsheet.reaction`, of `phase.reactive`
or of `units_v2.reacting` (`tests/x13/test_x13_verifier.py` pins it). It reads the inlets' amounts
from `x`, the claimed slots of the point, element matrices and formation data from the records and
ν from the revision, takes ln φ as read of the fresh method at the claimed slots
(`verify/claimed_phase.py`) and evaluates the ideal gases on its face.

- **V1** `conserved_balance.<unit>.<row>`: Σ_p A n_p - A n_I, summed exactly, within 1e-10 of
  Σ_c |A_c| n_I,c of that row, so that an element present in traces is judged at its own size.
  Rows: the elements, or for declared reactions an integer basis of what they conserve, each row
  named after the component that only it holds.
- **V2** `reaction_equilibrium.<unit>.<k>`: |ln(Q_k/K_k)| <= 1e-8 in every phase, for an exact basis
  of the reactions among the components present. Each reaction forms one component from the most
  abundant ones, so no trace is resolved against a larger amount.
- **V3** `reaction_support.<unit>`: the components with an amount are exactly those the reactions
  can form from the inlets (S+). An S+ component whose amount is +0.0 passes only where its
  equilibrium amount, by V2's reaction, is below the least normal double.

S+ is found by a linear program per absent component (HiGHS): the solver uses its own exact simplex.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import reduce
from typing import Any, Final, Literal

import numpy as np
from scipy.optimize import linprog

from openflowsheet.verify import CheckResult, evaluated, unsupported

__all__ = [
    "AFFINITY_TOLERANCE",
    "BALANCE_TOLERANCE",
    "ClaimedPhase",
    "Conserved",
    "ConservedLaw",
    "Mixture",
    "affinity",
    "claimed_mixture",
    "conserved_law",
    "equilibrium_checks",
    "formable",
    "inlets_of",
    "levels",
    "standard_gibbs",
]

type Row = tuple[Fraction, ...]
#: ν by component position.
type Reaction = Mapping[int, Fraction]
type Records = Sequence[tuple[str, Mapping[str, Any]]]

#: J/(mol K), Pa, K: the gas constant and the standard state of the records' formation data.
GAS_CONSTANT: Final = 8.31446261815324
P_STANDARD: Final = 1e5
#: V1, relative to the row's own amount, and V2, in ln(Q/K).
BALANCE_TOLERANCE: Final = 1e-10
AFFINITY_TOLERANCE: Final = 1e-8
#: ln of the least normal double: below it an amount is reported as +0.0 (section 2.7).
LN_LEAST: Final = math.log(2.2250738585072014e-308)


@dataclass(frozen=True)
class Conserved:
    """What the manifest and the revision say of one unit: the basis of its point `rx`, by point
    id, and its reactions' exact ν by component."""

    points: Mapping[str, Literal["elements", "references"]]
    reactions: tuple[Mapping[str, Fraction], ...] = ()


@dataclass(frozen=True)
class ConservedLaw:
    """What a reactor conserves: its rows over the components, by name."""

    components: tuple[str, ...]
    rows: tuple[Row, ...]
    names: tuple[str, ...]


@dataclass(frozen=True)
class ClaimedPhase:
    """One claimed phase: its amounts, with ln φ and v as the caller has read them of the fresh
    method there (`verify/claimed_phase.py`). `refused` says why one that was asked is `None`."""

    amounts: tuple[float, ...]
    ln_phi: tuple[float, ...] | None = None
    volume: float | None = None
    refused: str = ""


@dataclass(frozen=True)
class Mixture:
    """A claimed state with the fresh face it is judged on."""

    face: Any
    records: Records
    temperature: float
    pressure: float
    phases: tuple[ClaimedPhase, ...]


def _echelon(rows: Sequence[Row], order: Sequence[int]) -> tuple[list[Row], list[int]]:
    """The reduced echelon form with pivots taken in the column `order`, and the pivots."""
    left = [list(row) for row in rows]
    done: list[list[Fraction]] = []
    pivots: list[int] = []
    for j in order:
        at = next((i for i, row in enumerate(left) if row[j]), None)
        if at is None:
            continue
        pivot = left.pop(at)
        pivot = [a / pivot[j] for a in pivot]
        for row in (*left, *done):
            row[:] = [a - row[j] * b for a, b in zip(row, pivot, strict=True)]
        done.append(pivot)
        pivots.append(j)
    return [tuple(row) for row in done], pivots


def _null(rows: Sequence[Row], order: Sequence[int]) -> dict[int, dict[int, Fraction]]:
    """By column of `order` that is no pivot, the null vector that makes one of it from pivots."""
    reduced, pivots = _echelon(rows, order)
    return {
        j: {j: Fraction(1)} | {e: -row[j] for e, row in zip(pivots, reduced, strict=True) if row[j]}
        for j in order
        if j not in pivots
    }


def _element_law(components: tuple[str, ...], held: Sequence[Mapping[str, int]]) -> ConservedLaw:
    """The element matrix, `held` the atoms of each component."""
    elements = tuple(sorted({e for each in held for e in each}))
    rows = tuple(tuple(Fraction(each.get(e, 0)) for each in held) for e in elements)
    return ConservedLaw(components, rows, elements)


def conserved_law(
    basis: Literal["elements", "references"],
    records: Records,
    reactions: Sequence[Mapping[str, Fraction]],
) -> ConservedLaw:
    """The rows of a point with `basis`: the element matrix of `records`, or a basis of what
    `reactions` conserve, in integers."""
    components = tuple(c for c, _ in records)
    if basis == "elements":
        return _element_law(components, [record["elements"] for _, record in records])
    nu = [tuple(r.get(c, Fraction(0)) for c in components) for r in reactions]
    found: list[Row] = []
    names = []
    for free, vector in _null(nu, range(len(components))).items():
        scale = reduce(math.lcm, (a.denominator for a in vector.values()), 1)
        found.append(tuple(scale * vector.get(i, Fraction(0)) for i in range(len(components))))
        names.append(components[free])
    return ConservedLaw(components, tuple(found), tuple(names))


def formable(law: ConservedLaw, support: frozenset[int]) -> frozenset[int]:
    """S+: `support` and each component that some ν with law·ν = 0 makes while it uses up none
    that is absent."""
    width = len(law.components)
    matrix = np.array([[float(a) for a in row] for row in law.rows]).reshape(-1, width)
    bounds = [(None, None) if i in support else (0.0, 1.0) for i in range(width)]
    found = set(support)
    for i in range(width):
        if i in found:
            continue
        aim = np.zeros(width)
        aim[i] = -1.0
        # ν is a cone: the bound 1 makes the optimum positive (formable) or 0 (not)
        answer = linprog(aim, A_eq=matrix, b_eq=np.zeros(len(matrix)), bounds=bounds)
        if answer.status == 0 and answer.x[i] > 1e-9:
            found.add(i)
    return frozenset(found)


def inlets_of(law: ConservedLaw, amounts: Sequence[float]) -> list[tuple[float, ...]]:
    """The amounts of every inlet, from the point's inputs: one inlet after the other."""
    width = len(law.components)
    return [tuple(amounts[k : k + width]) for k in range(0, len(amounts), width)]


def claimed_mixture(face: Any, records: Records, claim: Any, reads: Sequence[Any]) -> Mixture:
    """The claim (`material.model.ClaimedState`) on the fresh `face`, with the `reads` of its slots
    (`claimed_phase.PhaseRead`)."""
    phases = tuple(
        ClaimedPhase(slot.n, read.ln_phi, read.volume, read.refused)
        for slot, read in zip(claim.slots, reads, strict=True)
    )
    return Mixture(face, records, claim.temperature, claim.pressure, phases)


def standard_gibbs(mixture: Mixture) -> list[float | None]:
    """g°_c/(RT) at T and 1 bar on the records' formation enthalpies and standard entropies; None
    where a record lacks one."""
    t = mixture.temperature
    h, _, s = mixture.face.ideal_gas(np.array([t]))
    found: list[float | None] = []
    for i, (_, record) in enumerate(mixture.records):
        entry: Mapping[str, Any] = next(
            (e for e in record.get("formation") or () if e["phase"] == "ig"), {}
        )
        if entry.get("h") is None or entry.get("s") is None:
            found.append(None)
            continue
        enthalpy = float(entry["h"]["value"]) + float(h[0][i])
        entropy = float(entry["s"]["value"]) + float(s[0][i])
        found.append((enthalpy - t * entropy) / (GAS_CONSTANT * t))
    return found


def levels(
    pressure: float,
    amounts: Sequence[float],
    ln_phi: Sequence[float],
    standard: Sequence[float | None],
) -> tuple[float, ...]:
    """μ_c/(RT) of each component of a phase of `amounts` at an amount of 1 mol/s, `ln_phi` as at
    the claim (at infinite dilution for an absent one): at the amount n it is this plus ln n. NaN
    without formation data."""
    shared = math.log(pressure / P_STANDARD) - math.log(math.fsum(amounts))
    return tuple(
        math.nan if g is None else g + f + shared for g, f in zip(standard, ln_phi, strict=True)
    )


def affinity(nu: Reaction, level: Sequence[float], amounts: Sequence[float]) -> float:
    """ln(Q/K) of the reaction `nu` among components with an amount."""
    terms = [float(a) * part for i, a in nu.items() for part in (level[i], math.log(amounts[i]))]
    return math.fsum(terms)


def _judged(
    formed: int, nu: Reaction, level: Sequence[float], amounts: Sequence[float]
) -> tuple[float, bool]:
    """ln(Q/K) of `nu` in one phase, and whether the component `formed` is missing there: absent,
    though its amount at equilibrium is not below the least normal double."""
    others = {i: a for i, a in nu.items() if i != formed}
    if any(amounts[i] == 0.0 for i in others):
        return math.inf, False
    if amounts[formed] > 0.0:
        return affinity(nu, level, amounts), False
    ln_formed = -affinity(others, level, amounts) - level[formed]  # the coefficient is 1
    return 0.0, ln_formed >= LN_LEAST


def equilibrium_checks(
    unit: str, law: ConservedLaw, feeds: Sequence[Sequence[float]], mixture: Mixture
) -> list[CheckResult]:
    """V1, V2 and V3 at the claim `mixture` of the inlets `feeds` (module docstring)."""
    amounts, fed = (
        [sum(map(Fraction, column), Fraction(0)) for column in zip(*rows, strict=True)]
        for rows in ([phase.amounts for phase in mixture.phases], feeds)
    )
    balances = [
        _balance(unit, name, row, amounts, fed)
        for name, row in zip(law.names, law.rows, strict=True)
    ]
    reachable = formable(law, frozenset(i for i, a in enumerate(fed) if a > 0))
    foreign = sum(1 for i, a in enumerate(amounts) if a > 0 and i not in reachable)
    reactions = _null(law.rows, sorted(reachable, key=lambda i: (-amounts[i], i)))
    return balances + _reaction_checks(unit, reactions, mixture, foreign)


def _reaction_checks(
    unit: str, reactions: Mapping[int, Reaction], mixture: Mixture, foreign: int
) -> list[CheckResult]:
    """V2 of each of `reactions`, by the component it forms, and V3 with the `foreign`
    components: those with an amount that nothing can form."""
    standard = standard_gibbs(mixture)
    if any(standard[i] is None for nu in reactions.values() for i in nu):
        return [_unread(unit, "a reacting component without formation data")]
    phases = []
    for phase in mixture.phases:
        if phase.ln_phi is None:
            return [_unread(unit, phase.refused)]
        level = levels(mixture.pressure, phase.amounts, phase.ln_phi, standard)
        phases.append((level, phase.amounts))
    found, missing = [], 0
    for k, (formed, nu) in enumerate(reactions.items(), 1):
        judged = [_judged(formed, nu, level, amounts) for level, amounts in phases]
        missing += sum(lost for _, lost in judged)
        worst = max((value for value, _ in judged), key=abs)
        found.append(_row(f"reaction_equilibrium.{unit}.{k}", unit, worst, AFFINITY_TOLERANCE))
    return [*found, _row(f"reaction_support.{unit}", unit, float(foreign + missing), 0.0)]


def _unread(unit: str, reason: str) -> CheckResult:
    name = f"reaction_equilibrium.{unit}"
    return unsupported(id=name, category="phase_admissibility", subject=unit, reason=reason)


def _row(name: str, unit: str, value: float, tolerance: float) -> CheckResult:
    category: Final = "phase_admissibility"
    return evaluated(id=name, category=category, subject=unit, value=value, tolerance=tolerance)


def _balance(
    unit: str, name: str, row: Row, amounts: Sequence[Fraction], fed: Sequence[Fraction]
) -> CheckResult:
    off = sum((a * (n - f) for a, n, f in zip(row, amounts, fed, strict=True)), Fraction(0))
    size = sum((abs(a) * f for a, f in zip(row, fed, strict=True)), Fraction(0))
    return evaluated(
        id=f"conserved_balance.{unit}.{name}",
        category="material_balance",
        subject=unit,
        value=float(off),
        tolerance=BALANCE_TOLERANCE * float(size),
    )
