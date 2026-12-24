"""The constants of X13-spec section 2.4 and the kernel's typed failure.

`Controls` holds what the specification calls normative ("the constants are part of it"): a caller
never tunes them, a test may tighten one to reach a typed exit (X13.A27, A34).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

Stage = Literal["balance", "newton", "substitution", "steps", "split", "phases", "stability"]

#: A trial is a witness below this tangent-plane distance.
WITNESS_TM: Final = -1e-9


@dataclass(frozen=True, slots=True)
class Controls:
    """Section 2.4's constants, by the rule that reads them."""

    #: Stop (i): the last Newton step's largest relative change; the ideal stage's looser one.
    newton_stop: float = 1e-12
    ideal_stage_stop: float = 1e-3
    #: Stop (ii): σ, the largest |s_p|, the last M, and the largest |μ̄ − Bᵀλ|.
    split_accuracy: float = 1e-5
    split_reach: float = 1e-2
    affinity: float = 1e-10
    #: Stop (iii): the largest change of a substitution step where Newton is barred.
    barred_stop: float = 1e-9
    #: ε_G as a share of Σ|n μ̄|; the share of the predicted decrease a step must reach.
    resolution: float = 1e-14
    armijo: float = 1e-4
    #: Newton: refused from this reach on; cuts; misses allowed; steps in a row; barred iterates.
    refused_reach: float = 100.0
    cuts: int = 4
    misses: int = 3
    newton_run: int = 10
    barred_run: int = 3
    damped_shares: tuple[float, ...] = (0.95, 0.8, 0.5)
    #: The iterates before 4 (b) and (c) apply again after a restored state.
    patience: int = 10
    steps: int = 400
    openings: int = 8
    #: Substitution: the least step length; the largest stretched |Δ ln n|.
    shortest: float = 1e-12
    stretch: float = 40.0
    #: Step 4 (a): τ_β, and the composition and volume tolerance of two slots of one phase.
    tau_beta: float = 1e-12
    same_slot: float = 1e-6
    halvings: int = 200
    #: The inner solve: its last step, the basis slack, and a cap on its iterations (tests only).
    balance_stop: float = 1e-8
    basis_slack: float = 10.0
    balance_limit: int | None = None


CONTROLS: Final = Controls()


class ReactionEquilibriumNotConvergedError(ArithmeticError):
    """The typed outcome `reaction_equilibrium_not_converged(<stage>)`: no state is returned."""

    def __init__(self, stage: Stage) -> None:
        super().__init__(f"reaction_equilibrium_not_converged({stage})")
        self.stage: Stage = stage
