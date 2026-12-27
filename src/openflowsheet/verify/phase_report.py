"""The certificate's `phase_report` (ADR 0064 D7; LINE07-slice SL-14, D-S6).

`SolutionCertificate.phase_report` is optional: `None` for every run that has no discovered phase
point, and then **absent** from `as_document` and from `run/identity.py`'s R0 projection, so no
existing certificate, R0 or replay byte moves (F0 M3 and M5 prove it). When present it carries one
entry per state point whose phase set the method discovers, in the order the run reports them:

- `signature`: the point's active set rendered as its phases' renderings joined by `+`, in
  signature order (ADR 0062 D6), e.g. `VAPOR+LIQUID`;
- `labels`: the rendering of each active slot, signature order; `relabels`: the relabel and root
  switch records of the point's attempts (none at C = 1, `phase/labels.py`);
- `phase_stability`: `{result, claim_level, witness, trial_set, reason, near_threshold, tm_min}`;
  `result` is `stable`, `witness` or `unsupported` (D7's unsupported reasons), and `witness`, when
  there is one, is `{W, tm, trial}`: the trial composition, its tm* and the trial phase. `reason`
  is a word of a closed vocabulary per result (`REASONS`), so the R0 projection, which carries it,
  never carries a number (F5 slice review F-5). `stable` with reason `within_tau_beta` is a
  `local` pass on a set whose witness's slot was dropped by τ_β (ADR 0064 D1): `witness` is absent
  and `tm_min` keeps the witness's tm* (LINE07-X08 round 3, ruling 2).

This module is the type only, with its document and back; the independent check that re-judges a
report against a fresh composition is `verify/phase_check.py`. Floats are written as they are
(a non-finite `tm_min`, `tm` or `W` entry is refused: JSON has none). The report's R0 is
`run/identity.py`'s, on the document: every word and flag, no float (blueprint §8.3).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

__all__ = [
    "REASONS",
    "STABILITY_RESULTS",
    "UNSUPPORTED_REASONS",
    "PhaseReport",
    "PhaseStabilityEntry",
    "PointPhaseReport",
    "StabilityWitness",
]

StabilityResult = Literal["stable", "witness", "unsupported"]
#: `phase_stability.result`'s words.
STABILITY_RESULTS: Final = ("stable", "witness", "unsupported")
#: D7: the reasons a stability claim may be `unsupported` with (ADR 0064 Amendment 5, 64-m:
#: `trial_search_incomplete` and `trial_search_refused`, claim level `inconclusive`).
UNSUPPORTED_REASONS: Final = (
    "no_fugacity_model",
    "charged_species_tpd",
    "near_critical",
    "near_spinodal",
    "trial_search_incomplete",
    "trial_search_refused",
)
#: `phase_stability.reason`'s words, per result: a closed vocabulary, no free text (F-5).
REASONS: Final[Mapping[str, tuple[str, ...]]] = {
    "stable": ("stable", "no_inactive_candidate_answered", "within_tau_beta"),
    "witness": ("witness",),
    "unsupported": UNSUPPORTED_REASONS,
}


def _finite(value: float, where: str) -> float:
    if not math.isfinite(value):
        raise ValueError(f"phase_report: {where} is not finite ({value!r})")
    return float(value)


@dataclass(frozen=True, slots=True)
class StabilityWitness:
    """A trial that lowers the Gibbs energy: its composition `W` (component order), its tm* and
    the trial phase's rendering."""

    W: tuple[float, ...]
    tm: float
    trial: str

    def __post_init__(self) -> None:
        for index, value in enumerate(self.W):
            _finite(value, f"witness W[{index}]")
        _finite(self.tm, "witness tm")

    def as_document(self) -> dict[str, Any]:
        return {"W": list(self.W), "tm": self.tm, "trial": self.trial}

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> StabilityWitness:
        return cls(
            tuple(float(value) for value in document["W"]),
            float(document["tm"]),
            str(document["trial"]),
        )


@dataclass(frozen=True, slots=True)
class PhaseStabilityEntry:
    """D7's `phase_stability` of one point."""

    result: StabilityResult
    claim_level: str
    witness: StabilityWitness | None
    trial_set: str
    reason: str
    near_threshold: bool
    tm_min: float | None

    def __post_init__(self) -> None:
        if self.result not in STABILITY_RESULTS:
            raise ValueError(f"phase_report: stability result {self.result!r}")
        if (self.result == "witness") != (self.witness is not None):
            raise ValueError("phase_report: a witness is given exactly when the result is witness")
        if self.reason not in REASONS[self.result]:
            raise ValueError(f"phase_report: {self.result} reason {self.reason!r}")
        if self.tm_min is not None:
            _finite(self.tm_min, "tm_min")

    def as_document(self) -> dict[str, Any]:
        return {
            "result": self.result,
            "claim_level": self.claim_level,
            "witness": self.witness.as_document() if self.witness is not None else None,
            "trial_set": self.trial_set,
            "reason": self.reason,
            "near_threshold": self.near_threshold,
            "tm_min": self.tm_min,
        }

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> PhaseStabilityEntry:
        witness = document["witness"]
        tm_min = document["tm_min"]
        return cls(
            result=document["result"],
            claim_level=str(document["claim_level"]),
            witness=StabilityWitness.from_document(witness) if witness is not None else None,
            trial_set=str(document["trial_set"]),
            reason=str(document["reason"]),
            near_threshold=bool(document["near_threshold"]),
            tm_min=float(tm_min) if tm_min is not None else None,
        )


@dataclass(frozen=True, slots=True)
class ReactionEquilibriumEntry:
    """The kernel's evidence at a point with a `basis` (ADR 0082): the basis species, the accuracy
    σ, and whether G left the number of phases to the stability test (X13-spec 2.4)."""

    basis_species: tuple[str, ...]
    accuracy: float
    near_threshold: bool

    def as_document(self) -> dict[str, Any]:
        return {
            "basis_species": list(self.basis_species),
            "accuracy": _finite(self.accuracy, "accuracy"),
            "near_threshold": self.near_threshold,
        }

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> ReactionEquilibriumEntry:
        return cls(
            tuple(str(c) for c in document["basis_species"]),
            float(document["accuracy"]),
            bool(document["near_threshold"]),
        )


@dataclass(frozen=True, slots=True)
class PointPhaseReport:
    """One discovered point's entry."""

    point_id: str
    signature: str
    labels: tuple[str, ...]
    relabels: tuple[str, ...]
    phase_stability: PhaseStabilityEntry
    #: A point with a `basis` only; the member is absent at any other.
    reaction_equilibrium: ReactionEquilibriumEntry | None = None

    def __post_init__(self) -> None:
        if self.signature != "+".join(self.labels):
            raise ValueError(
                f"phase_report: {self.point_id}'s signature {self.signature!r} is not its labels"
            )

    def as_document(self) -> dict[str, Any]:
        document = {
            "point_id": self.point_id,
            "signature": self.signature,
            "labels": list(self.labels),
            "relabels": list(self.relabels),
            "phase_stability": self.phase_stability.as_document(),
        }
        if self.reaction_equilibrium is not None:
            document["reaction_equilibrium"] = self.reaction_equilibrium.as_document()
        return document

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> PointPhaseReport:
        return cls(
            point_id=str(document["point_id"]),
            signature=str(document["signature"]),
            labels=tuple(str(label) for label in document["labels"]),
            relabels=tuple(str(record) for record in document["relabels"]),
            phase_stability=PhaseStabilityEntry.from_document(document["phase_stability"]),
            reaction_equilibrium=ReactionEquilibriumEntry.from_document(
                document["reaction_equilibrium"]
            )
            if "reaction_equilibrium" in document
            else None,
        )


@dataclass(frozen=True, slots=True)
class PhaseReport:
    """D7's report: one entry per discovered point, point ids unique."""

    points: tuple[PointPhaseReport, ...]

    def __post_init__(self) -> None:
        ids = [point.point_id for point in self.points]
        if len(set(ids)) != len(ids):
            raise ValueError(f"phase_report: repeated point ids in {ids}")

    def as_document(self) -> dict[str, Any]:
        return {"points": [point.as_document() for point in self.points]}

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> PhaseReport:
        points: Sequence[Mapping[str, Any]] = document["points"]
        return cls(tuple(PointPhaseReport.from_document(point) for point in points))
