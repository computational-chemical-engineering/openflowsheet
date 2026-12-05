"""PR-INV's material model for the routed-row tests (F6-W4b2b): `cubic.pr-v1` over X08's W, HO
(registration X08 PR-INV: z = (0.5, 0.5), 5 bar), and the molar masses of the registration."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "f4"), str(ROOT / "tests")]

from compose_support import SUBSTREAM, method  # type: ignore[import-not-found]  # noqa: E402
from material_support import ELEMENTAL, POLICY  # type: ignore[import-not-found]  # noqa: E402
from test_x08_lock import x08_lock  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import compose_method  # noqa: E402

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
