"""`std.sink` (sheet §4.2): port `inlet`; no rows, no points, no forms. Its inlet's derived T
is a stream point (C7), the verifier's (SL-17)."""

from __future__ import annotations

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

__all__ = ["MANIFEST", "Sink"]

MODEL_ID: Final = "std.sink"
MANIFEST: Final = common_manifest(
    ports=[material_port("inlet", "inlet")],
    initialization={"strategy": "none", "notes": "A sink holds no variable."},
    causal_evaluation=False,
    semantic_roles=["product_sink"],
)


class Sink:
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(
        descriptor(MODEL_ID, "Standard sink", MANIFEST, ["openflowsheet/std/sink.py"])
    )
    self_sha256 = self_sha256(__file__)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, ())

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        return ContributionV2()
