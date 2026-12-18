"""PRISMA-FIX2's compiled flowsheet: `prisma_face.PrismaFace` (registration 3.2's synthetic ideal
gas beside the production isotherm model) as the face of a `NativeProvider` under a
`MaterialModel`, assembled as `tests/f6/sheet_method.py` assembles the sheet method (review N5,
DECISION PRISMA-WO2-4 reversed).

The lock is X08's three-component lock (`x08_lock`); its ids W, H, HO stand for CO2, N2 and the
sorbent S, in that order, and the face names them so (the verifier matches components by name).
The material model and the `mat-v1` connections carry registration 3.2's molar masses (CO2, N2,
M_s), so ĥ = Ḣ / ṁ with ṁ = Σ n_i M_i, the sorbent's mass included.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
for part in ("tests", "tests/f4", "tests/f5", "tests/f6", "tests/prisma"):
    sys.path.insert(0, str(ROOT / part))

from compose_support import SUBSTREAM, method  # type: ignore[import-not-found]  # noqa: E402
from material_support import ELEMENTAL, POLICY  # type: ignore[import-not-found]  # noqa: E402
from prisma_face import PrismaFace  # noqa: E402
from sheet_method import DEFINITION_SHA, RUN_POLICY, Sheet  # noqa: E402
from test_isotherm_model import GAS, parameters  # noqa: E402
from test_x08_lock import x08_lock  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_compiled_run import V2Problem, _Topology  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402

#: The lock's ids standing for CO2, N2 and the sorbent S (module docstring).
COMPONENTS: Final = ("W", "H", "HO")
GASES: Final = ("CO2", "N2")


def prisma_face(name: str = "NE", validity: tuple[float, float] | None = None) -> PrismaFace:
    """`test_prisma_flash.face(name)` on the lock's ids: the gas W, H and the sorbent HO."""
    cp = tuple(float(GAS[g]["cp"]) for g in GASES)
    masses = tuple(float(GAS[g]["M"]) for g in GASES)
    p = parameters(name, validity=validity)
    p = dataclasses.replace(p, sorbent=COMPONENTS[2], adsorbates=COMPONENTS[:2])
    return PrismaFace(p, COMPONENTS[:2], cp, masses)


class _PrismaModel(MaterialModel):
    """The material model with registration 3.2's molar masses (module docstring)."""

    masses: tuple[float, ...] = ()

    def _masses(self, composition: Composition) -> tuple[float, ...]:
        return self.masses


def fresh(
    name: str = "NE", validity: tuple[float, float] | None = None
) -> tuple[MaterialModel, NativeProvider]:
    """A material model over the face (`sheet_method.fresh`'s assembly)."""
    lock = x08_lock(COMPONENTS)
    descriptor = method("cubic.pr-v1")
    pr = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(pr, NativeProvider)
    assert pr.describe().components == COMPONENTS
    face = prisma_face(name, validity)
    description = dataclasses.replace(
        pr.describe_method(),
        fluid_model=face.fluid_model,
        phase_models=face.phase_model_supports(),
    )
    provider = NativeProvider(face, pr.describe(), description)  # type: ignore[arg-type]
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = _PrismaModel(lock, [composition], energy_scales(POLICY))
    model.masses = face.molar_masses
    return model, provider


def connection(name: str, masses: tuple[float, ...]) -> ConnectionLayout:
    """A `mat-v1` `h_mass` connection of the substream holding the gas and the sorbent."""
    facts = MaterialFacts(
        COMPONENTS,
        {c: ComponentFacts("mol", m) for c, m in zip(COMPONENTS, masses, strict=True)},
        {},
    )
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [
            {
                "id": SUBSTREAM,
                "kind": "fluid",
                "components": list(COMPONENTS),
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    return draft_connection(ConnectionInput(name, "sheet", instance, DEFINITION_SHA), facts)


@dataclasses.dataclass
class PrismaSheet(Sheet):
    """`sheet_method.Sheet` over the PrISMa face (`fresh(name, validity)`)."""

    name: str = "NE"
    validity: tuple[float, float] | None = None

    def connection(self, name: str) -> ConnectionLayout:
        masses = prisma_face(self.name, self.validity).molar_masses
        return self.connections.setdefault(name, connection(name, masses))

    def problem(self) -> V2Problem:
        pair = fresh(self.name, self.validity)
        kinds: dict[str, Any] = {
            c.variable_id(s): s.quantity_kind for c in self.connections.values() for s in c.slots
        }
        forms = {}
        for found, _ in self.units:
            contribution = found.model.contribute(
                found.model.declare(found.binding), found.wiring, None, "steady"
            )
            kinds.update((v.vid, v.quantity_kind) for v in contribution.owned_variables)
            forms.update(((found.binding.instance, f.id), f) for f in contribution.forms)
        kinds.update((s.target, s.kind) for s in self.specifications if s.derived is not None)
        topology = _Topology(
            dict(self.connections),
            tuple(u for u, _ in self.units),
            tuple(t for _, t in self.units),
            forms,
            kinds,
            tuple(self.specifications),
        )
        return V2Problem(self.compile(pair), pair[0], topology, RUN_POLICY)
