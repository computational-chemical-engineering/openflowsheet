"""The Wilson K-values of a phase model with critical constants: the starts of the stability tests
(ADR 0064 D5: `phase/trials.py`; X13-spec 2.4: `reaction/slots.py`).

Below both, so that the reaction kernel reads nothing of the phase service that calls it."""

from __future__ import annotations

from typing import Final

import numpy as np

from openflowsheet.methods.phase_model import Array, PhaseModelEvaluator

__all__ = ["wilson_k"]

#: Wilson's constant in ln K = ln(P_c/P) + 5.373 (1 + ω)(1 − T_c/T).
_WILSON: Final = 5.373


def wilson_k(evaluator: PhaseModelEvaluator, temperature: float, pressure: float) -> Array | None:
    """(P_c/P) exp(5.373 (1 + ω)(1 − T_c/T)); None for a face without `critical_constants`."""
    critical = getattr(evaluator, "critical_constants", None)
    if critical is None:
        return None
    tc, pc, omega = (np.asarray(part, dtype=float) for part in critical)
    k: Array = (pc / pressure) * np.exp(_WILSON * (1.0 + omega) * (1.0 - tc / temperature))
    return k
