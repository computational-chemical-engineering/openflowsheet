"""The phase-attempt contract's dispatch. ADR 0064 D3 (F5-S2a; LINE07-slice SL-04).

`F5-phase-contract-v3` is ADR 0005 D1's third rule set. **Dispatch:** a run that compiles through
the v1 path (a v1 document, or a v2 document lowered by ADR 0062 D12) runs T05b's controller code
unchanged under it: wherever that code reads `T05b-phase-contract-v2`'s rules, it reads them under
v3 too (`t05b_rules`). Every v2-compiled run takes the generalised controller (`phase/contract.py`,
F5-S2b), and only under v3: a v2-compiled run whose policy names another value is refused
`construct_unavailable(phase_contract:<value>, F5)` (`v2_compiled_refusal`).

E-F5-1 (`tests/f5/test_dispatch.py`) is the proof that the v1 path is unchanged: the F0 corpus
under v3 gives the registered bundles' attempts, events and floats bit for bit, and only the
policy (its `phase_contract`, hence `policy_sha256`) differs.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.orchestrator.phase_contract import CONTRACT_V2
from openflowsheet.registry.tokens import Coded

__all__ = [
    "CONTRACT_V3",
    "DISCRETE_COORDINATES",
    "T05B_RULES",
    "t05b_rules",
    "v2_compiled_refusal",
]

#: ADR 0064 D3: the third rule set.
CONTRACT_V3: Final = "F5-phase-contract-v3"

#: The values under which the v1 path applies T05b's rules (T05b spec §6–§7): v2's own, and v3's
#: by ADR 0064 D3's dispatch rule.
T05B_RULES: Final = frozenset({CONTRACT_V2, CONTRACT_V3})

#: ADR 0064 D3: F5's built-in discrete coordinates (F1 kind `discrete_coordinate`), by id, with
#: their titles; `scripts/registry_builtin.py` writes them to `registry/builtin/phase.json`.
#: `phase_set` is one state point's phase set (one count chain per family and qualifier); its
#: values are `material.phase_id.render_phase_set`'s renderings. The generalised controller that
#: reads it is F5-S2b's (`phase/contract.py`); the v1 path never does.
DISCRETE_COORDINATES: Final[Mapping[str, str]] = MappingProxyType(
    {"phase_set": "Discrete coordinate phase_set (phase set per state point)"}
)


def t05b_rules(contract: str) -> bool:
    """Whether a v1-path run under `contract` applies T05b's rules (else T03's, v1)."""
    return contract in T05B_RULES


def v2_compiled_refusal(policy: SolvePolicy) -> Coded | None:
    """ADR 0064 D3: `None` when a v2-compiled run may run under `policy` (its contract is v3),
    else `construct_unavailable(phase_contract:<value>, F5)`."""
    if policy.phase_contract == CONTRACT_V3:
        return None
    return Coded(
        "construct_unavailable",
        {"construct": f"phase_contract:{policy.phase_contract}", "foundation": "F5"},
    )
