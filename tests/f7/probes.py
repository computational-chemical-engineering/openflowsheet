"""Test-only dynamic units (ADR 0066 E-F7-3): `ProbeVessel`, a water volume with one amount holdup
and a PI integral on its outlet pressure.

One material inlet and outlet (`mat-v1`, H2O), one control volume `cv`. Rows, in this order:

- `rate` (`state_rate`): sp - P_out, the rate of the integral `~r[integral]`;
- `output`: x[out] - gain (sp - P_out + r / tau);
- `n_hold[H2O]` (`holdup_balance`, kind `amount`): n_in - n_out, the rate of `#cv~N[H2O]`;
- `contents`: x[content] - sum of `amount_weighted(h)` at the point `held` over the volume's
  contents, PH at the owned `x[h]`, `x[p]`; an algebraic row in J.

Its differential pairs are contributed in the reverse of the row order. `change` replaces members
of the contribution, to build the refused ones.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f6"))

from probe_units import PH, SUBSTREAM, ids, owned  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.compile.spec import EquationSpec  # noqa: E402
from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.material.vid import VariableId  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2.points import handle  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    ContributionV2,
    HoldupDecl,
    OwnedVariable,
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

SETPOINT: Final = 2.0e6
GAIN: Final = 0.5
TAU: Final = 40.0


def held_amount(instance: str) -> str:
    owner = tuple(instance.split("/"))
    return VariableId(owner, "N", ("H2O",), substream=SUBSTREAM, point="cv").render()


class ProbeVessel:
    model_id = "test.probe_vessel"
    version = "1.0.0"

    def __init__(self, change: Callable[[ContributionV2], ContributionV2] = lambda c: c) -> None:
        self.change = change

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        name = binding.instance
        return UnitDeclaration(
            instance=name,
            model=(self.model_id, self.version, "e" * 64, "5" * 64),
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(("held", PH, "method", "main"),),
            control_volumes=("cv",),
            rows=("rate", "output", "n_hold[H2O]", "contents"),
            owned_variables=(
                held_amount(name),
                owned(name, "x", "h"),
                owned(name, "x", "p"),
                owned(name, "x", "content"),
                owned(name, "r", "integral"),
                owned(name, "x", "out"),
            ),
            parameters=(owned(name, "p", "sp"),),
            forms=(),
            routing=(),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        inlet, outlet = (ids(wiring.material[port][0]) for port in ("inlet", "outlet"))
        amount, _, _, content, integral, out = decl.owned_variables
        (sp,) = decl.parameters

        def rate(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return p[sp] - x[outlet["P"]]

        def output(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[out] - GAIN * (p[sp] - x[outlet["P"]] + x[integral] / TAU)

        def hold(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[inlet["n"]] - x[outlet["n"]]

        def contents(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[content] - handle(o, "held").amount_weighted("h", "VAPOR")

        rows = (
            RowSpecV2(EquationSpec("rate", rate, "state_rate"), "pressure", (-1, 1, -2) + (0,) * 4),
            RowSpecV2(
                EquationSpec("output", output, "algebraic"), "pressure", dimension_of("pressure")
            ),
            RowSpecV2(
                EquationSpec("n_hold[H2O]", hold, "holdup_balance"),
                "molar_flow",
                dimension_of("molar_flow"),
            ),
            RowSpecV2(
                EquationSpec("contents", contents, "algebraic"), "energy", dimension_of("energy")
            ),
        )
        kinds = (
            ("amount", "holdup"),
            ("specific_enthalpy", "input"),
            ("pressure", "input"),
            ("energy", "contents"),
            ("integral(pressure)", "rate_state"),
            ("pressure", "signal"),
        )
        return self.change(
            ContributionV2(
                rows=rows,
                owned_variables=tuple(
                    OwnedVariable(vid, kind, role)
                    for vid, (kind, role) in zip(decl.owned_variables, kinds, strict=True)
                ),
                parameters=((sp, SETPOINT),),
                state_points=(
                    StatePointRequest(
                        "held",
                        "main",
                        ("holdup", "cv"),
                        PH,
                        ("h",),
                        inputs=(("variable", "h"), ("variable", "p")),
                    ),
                ),
                holdups=(HoldupDecl("cv", "main", SUBSTREAM, (amount,)),),
                differential_pairs=(
                    DifferentialPair("n_hold[H2O]", amount, "holdup", "amount"),
                    DifferentialPair("rate", integral, "rate_state", None),
                ),
            )
        )
