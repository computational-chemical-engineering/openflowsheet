"""`std.pid` (sheet §4.9; ADR 0065 D10): the steady controller. No material port; signal ports
`pv` (inlet) and `out` (outlet), each of its connection's quantity kind (DECISION F6-WO7b-2: the
kinds are the loop's, read at binding, `WiringV2.kinds`; the manifest states `from_port`).

Parameters: `sp` (pv's kind), `out_min`, `out_max` (out's kind; D2: out_min <= out_max), the
structural choices `action` (`direct` | `reverse`, Q5.R9's sigma = -1 | +1) and `law` (`pi` |
`p`; steady mode needs integral action, `p` is `mode_unsupported(steady, proportional_only)`),
and `gain` (unused in steady mode). DECISION F6-WO7b-4 for `law` and `gain`.

Owned variable: the `out` connection's `<c>~s` (role `signal`). One row `pid`, chosen by the F1
coordinate `controller_regime` (`units_v2.controller`): built as `tracking`, sp - pv (pv's kind);
a saturated regime swaps it for out - out_min or out - out_max (`application.v2_controllers`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Final

from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    self_sha256,
)
from openflowsheet.units_v2.controller import ACTIONS
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "FROM_PORT", "MANIFEST", "Pid"]

MODEL_ID: Final = "std.pid"
#: The manifest kind of a port, parameter or row whose kind is its connection's (F6-WO7b-2).
FROM_PORT: Final = "from_port"
#: The structural choices (not parameter ids: `_DECLARED`).
STRUCTURAL: Final = ("action", "law")


def _quantity(name: str, manipulable: bool = True) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": FROM_PORT,
        "structural": False,
        "domain": {"integer": False},
        "manipulable": manipulable,
    }


def _choice(name: str, values: list[str]) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": "dimensionless",
        "structural": True,
        "domain": {"values": values, "integer": False},
        "manipulable": False,
    }


def _signal_port(name: str, direction: str) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "signal",
        "direction": direction,
        "multiplicity": 1,
        "subset_fill": False,
        "quantity_kind": FROM_PORT,
    }


MANIFEST: Final = common_manifest(
    ports=[_signal_port("pv", "inlet"), _signal_port("out", "outlet")],
    parameters=[
        _quantity("sp"),
        _quantity("out_min", False),
        _quantity("out_max", False),
        _choice("action", sorted(ACTIONS)),
        _choice("law", ["p", "pi"]),
        {
            "name": "gain",
            "quantity_kind": "dimensionless",
            "structural": False,
            "domain": {"integer": False},
            "manipulable": False,
        },
    ],
    rows=[
        {
            "id": "pid",
            "accumulation": {"kind": "algebraic"},
            "quantity_kind": FROM_PORT,
            # the row's dimension is pv's (tracking) or out's (saturated), bound per loop
            "dimension": [0, 0, 0, 0, 0, 0, 0],
            "statement": "tracking: sp - pv = 0; saturated: out - out_min = 0 | out - out_max = 0",
        }
    ],
    t_seed="first_flowing_inlet",
    initialization={"strategy": "upstream_propagation", "notes": "out from its connection."},
    causal_evaluation=False,
    semantic_roles=["controller"],
    validity={"domain": {}, "limitations": []},
    # sheet §4.10's `pid` row: no material port, so no feed and no material case (DECISION
    # F6-WO7b-5)
    coverage={"parameters": {}, "specifications": []},
)
#: The declaration's manifest: the structural choices are no parameter ids.
_DECLARED: Final = {
    **MANIFEST,
    "parameters": [p for p in MANIFEST["parameters"] if p["name"] not in STRUCTURAL],
}

DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Steady controller",
    MANIFEST,
    ["openflowsheet/std/pid.py"],
    factory=__name__,
    requires=(),
)


class Pid:
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(
        self, sp: float, out_min: float, out_max: float, action: str, law: str, gain: float
    ) -> None:
        self.sp, self.out_min, self.out_max = sp, out_min, out_max
        self.sigma = ACTIONS[action]
        self.law, self.gain = law, gain

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        """D3's declaration; the owned variable is the `out` connection's `<c>~s`."""
        found = declaration(self, binding, _DECLARED, ("pid",))
        (out,) = binding.ports["out"]
        owned = (*found.owned_variables, signal_variable_id(out.connection))
        return replace(found, owned_variables=owned)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (pv,), (out,) = wiring.variables["pv"], wiring.variables["out"]
        sp, out_min, out_max, gain = decl.parameters
        pv_kind, pv_dimension = wiring.kinds[pv]
        out_kind = wiring.kinds[out][0]

        def tracking(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return p[sp] - x[pv]

        return ContributionV2(
            rows=(algebraic_row("pid", tracking, pv_kind, pv_dimension),),
            owned_variables=(OwnedVariable(out, out_kind, "signal"),),
            parameters=(
                (sp, self.sp),
                (out_min, self.out_min),
                (out_max, self.out_max),
                (gain, self.gain),
            ),
        )


#: D7's factory (`implementation.factory`): model id -> constructor from SI parameters.
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], Pid]]] = {
    MODEL_ID: lambda p: Pid(p["sp"], p["out_min"], p["out_max"], p["action"], p["law"], p["gain"]),
}
