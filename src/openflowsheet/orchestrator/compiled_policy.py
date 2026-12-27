"""The v2-compiled route's registered solve policy (LINE07-SL-18-R ruling 1; F6 decisions S18a-5 to
S18a-7).

`F6_COMPILED_V1` (`F6-compiled-v1`) and the nominal and row-tolerance tables it is built from moved
here verbatim from `application/v2_compiled_run.py` (SL-18d, DECISION F8-SL18d-1), so that
`orchestrator/policies.py` registers it without an upward import from `application`. The move moved
no byte of the policy document: `policy_sha256(F6_COMPILED_V1)` is the same before and after
(`tests/test_f8_route_policy.py`, d4).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from openflowsheet.numerics.solve_record import EnergyCheckPolicy, SolvePolicy
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3

__all__ = ["F6_COMPILED_V1"]

#: The registered policy's kind nominals: SYN-001's, with ĥ's c_ref·s_T and Ṡ's
#: `heat_rate`/`temperature` (ruling F6-S1 §6 item 6), as SL-17's FB-04 policy carried them.
#: `dimensionless` 1.0 is R-536's registered pure-number nominal (W3-R5, W3 rulings §18).
_NOMINALS: Final[Mapping[str, float]] = {
    "molar_flow": 3.0,
    "specific_enthalpy": 2.0e5,
    "pressure": 1.0e5,
    "temperature": 100.0,
    "entropy_flow": 1.0e3,
    "heat_rate": 1.0e5,
    "power": 1.0e5,
    "dimensionless": 1.0,
}
#: Its row tolerances, absolute with relative 0: SL-15's (Pa, W and J/kg 1e-6, otherwise 1e-9);
#: `dimensionless` takes the rule's 1e-9 (the `{derived: vapor_fraction}` pin row; W3-R5, W3
#: rulings §18).
_ROW_TOLERANCES: Final[Mapping[str, float]] = {
    "molar_flow": 1e-9,
    "pressure": 1e-6,
    "temperature": 1e-9,
    "specific_enthalpy": 1e-6,
    "entropy_flow": 1e-9,
    "heat_rate": 1e-6,
    "dimensionless": 1e-9,
}
#: The route's registered solve policy (LINE07 slice SL-18a; F6 decisions S18a-5 to S18a-7): a
#: v2 root (T05b spec §6.6 as amended, R-560; `tests/test_t05b_literal.py` `V2_SOURCES`), the
#: defaults with ADR 0064 D3's contract `F5-phase-contract-v3`, the nominals and row tolerances
#: above, ADR 0064 Amendment 11's cycle rule, and ADR 0063 D6's registered `energy_check` (c_ref
#: 2.0e3 J/(kg K), ΔT_ref 100 K). A v2 policy without `energy_check` is refused before the solve
#: (ruling S3-4).
F6_COMPILED_V1: Final[SolvePolicy] = SolvePolicy(
    policy_id="F6-compiled-v1",
    residual_tolerances={
        kind: {"absolute": value, "relative": 0.0, "scale": _NOMINALS[kind]}
        for kind, value in _ROW_TOLERANCES.items()
    },
    scales=dict(_NOMINALS),
    cycle_rule="no_repeated_signature_without_progress",
    phase_contract=CONTRACT_V3,
    energy_check=EnergyCheckPolicy(capacity_ref=2.0e3, delta_T_ref=100.0),
)
