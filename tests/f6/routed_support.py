"""PR-INV's material model for the routed-row tests (F6-W4b2b): `cubic.pr-v1` over X08's W, HO
(registration X08 PR-INV: z = (0.5, 0.5), 5 bar), and the molar masses of the registration.
MG-LL's (F6-W4b2c): X08's MG face (`tests/f5/x08_methods.mg()`) under the same lock."""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "f4"), str(ROOT / "tests"), str(ROOT / "tests" / "f5")]

from compose_support import SUBSTREAM, method  # type: ignore[import-not-found]  # noqa: E402
from material_support import ELEMENTAL, POLICY  # type: ignore[import-not-found]  # noqa: E402
from test_x08_lock import x08_lock  # type: ignore[import-not-found]  # noqa: E402
from x08_methods import MG_M, mg  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.description import PhaseModel  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402

REFERENCE: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
MASSES: Final = {c: float(REFERENCE["inputs"]["PR"]["M"][c]) for c in ("W", "HO")}
Z: Final = (0.5, 0.5)
P: Final = 5e5


def pr_inv() -> MaterialModel:
    """A fresh material model: `cubic.pr-v1` on W, HO."""
    lock = x08_lock(("W", "HO"))
    descriptor = method("cubic.pr-v1")
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return MaterialModel(lock, [composition], energy_scales(POLICY))


#: MG-LL's feed (registration X08 MG-LL: z = (0.4, 0.6), 300 K, 1 bar) and its molar masses
#: under the lock's two component ids (W carries MA's, HO MB's).
MG_MASSES: Final = dict(zip(("W", "HO"), MG_M, strict=True))
MG_Z: Final = (0.4, 0.6)
MG_P: Final = 1e5


class _MgModel(MaterialModel):
    """A test-only material model whose substream masses are MG's `MG_M`: MG has no records,
    and the router's rho = 1/v reads the point's masses (`MaterialModel._masses`)."""

    def _masses(self, composition: Composition) -> tuple[float, ...]:
        return tuple(MG_M)


def mg_ll() -> MaterialModel:
    """A fresh material model: X08's MG face (phase models VAPOR, LIQUID) as a native provider
    over the W, HO lock's substream, with `cubic.pr-v1`'s capabilities and description but MG's
    fluid model and phase models."""
    lock = x08_lock(("W", "HO"))
    descriptor = method("cubic.pr-v1")
    pr = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(pr, NativeProvider)
    face = mg()
    ids = pr.describe().components
    description = dataclasses.replace(
        pr.describe_method(),
        fluid_model=face.fluid_model,
        phase_models=tuple(PhaseModel(phase, ids) for phase in face.phase_models),
    )
    provider = NativeProvider(face, pr.describe(), description)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return _MgModel(lock, [composition], energy_scales(POLICY))
