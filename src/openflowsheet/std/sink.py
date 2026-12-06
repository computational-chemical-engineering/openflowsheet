"""`std.sink` (sheet §4.2): port `inlet`; no rows, no points, no forms. Its inlet's derived T
is a stream point (C7), the verifier's (SL-17)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    material_port,
    self_sha256,
)
from openflowsheet.units_v2.types import ContributionV2, UnitBinding, UnitDeclaration, WiringV2

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "Sink"]

MODEL_ID: Final = "std.sink"
MANIFEST: Final = common_manifest(
    ports=[material_port("inlet", "inlet")],
    initialization={"strategy": "none", "notes": "A sink holds no variable."},
    causal_evaluation=False,
    semantic_roles=["product_sink"],
    # D16's generated case (scripts/coverage_matrix.py; DECISION F6-W5b6a-2)
    coverage={
        "feed": "vapour",
        "parameters": {},
        "specifications": [],
    },
)

#: The unit's `unit_model` descriptor, registered in the built-in table `std.json`.
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Standard sink", MANIFEST, ["openflowsheet/std/sink.py"], factory=__name__
)


class Sink:
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, ())

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        return ContributionV2()


#: D7's factory of the descriptor (`implementation.factory`, key the model id): model id ->
#: constructor from the instance's SI parameters (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1).
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], Sink]]] = {
    MODEL_ID: lambda p: Sink(),
}
