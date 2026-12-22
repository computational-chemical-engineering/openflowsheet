"""`demo_units.pressure_drop`: the outlet is the inlet at a pressure lower by `dp`.

Ports `inlet`, `outlet`; parameter `dp` (Pa, >= 0). Rows, on an `h_mass` connection:

- `mole[<c>]`: n_out,c - n_in,c, one per carried amount;
- `drop_p`: P_out - P_in + dp;
- `drop_h`: h_out - h_in (adiabatic, no work).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from openflowsheet.std import (
    declaration,
    descriptor_sha256,
    dimension,
    self_sha256,
    stream,
)
from openflowsheet.units_v2.types import (
    ContributionV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)
from openflowsheet_demo_units import PRESSURE_DROP

__all__ = ["PressureDrop", "build"]

MANIFEST: Final = PRESSURE_DROP["payload"]


class PressureDrop:
    model_id = PRESSURE_DROP["id"]
    version = PRESSURE_DROP["version"]
    descriptor_sha256 = descriptor_sha256(PRESSURE_DROP)
    self_sha256 = self_sha256(__file__, PRESSURE_DROP)
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]

    def __init__(self, dp: float) -> None:
        self.dp = dp

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        moles = tuple(f"mole[{c}]" for c in binding.ports["outlet"][0].carried)
        return declaration(self, binding, MANIFEST, (*moles, "drop_p", "drop_h"))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (inlet,), (outlet,) = wiring.material["inlet"], wiring.material["outlet"]
        into, out = stream(inlet), stream(outlet)
        (dp,) = decl.parameters

        def difference(a: str, b: str) -> Callable[..., Any]:
            return lambda x, o, p, aux: x[a] - x[b]

        def drop_p(x: Mapping[str, Any], o: Mapping[str, Any], p: Any, a: Any) -> Any:
            return x[out.pressure] - x[into.pressure] + p[dp]

        def row(name: str, function: Callable[..., Any], kind: str) -> Any:
            return algebraic_row(name, function, kind, dimension(kind))

        moles = [name for name in decl.rows if name.startswith("mole[")]
        return ContributionV2(
            rows=(
                *(
                    row(name, difference(o, i), "molar_flow")
                    for name, o, i in zip(moles, out.amounts, into.amounts, strict=True)
                ),
                row("drop_p", drop_p, "pressure"),
                row("drop_h", difference(out.h, into.h), "specific_enthalpy"),
            ),
            parameters=((dp, self.dp),),
        )


def build(parameters: Mapping[str, float]) -> PressureDrop:
    """The descriptor's factory: the unit from the instance's parameters in SI."""
    return PressureDrop(parameters["dp"])
