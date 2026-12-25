"""W3-WO6 step 0: two untyped failures made typed (FINDING W3-WO3b-F1, FINDING W3-S3-F1).

(1) A βP point opened dormant (sheet C4: its one family, no face) and then evaluated at a flowing
state, as the E-F6-9 generator's all-dormant top+bottom pattern does after a Newton step leaves
±1e-13 on the dormant amounts, raised `KeyError: 's'` in the declared-phase evaluation; it is the
`DomainError` `state_outside_domain(<point>)` (DECISION W3-WO6-1), which the backend reports as an
invalid trial state. (2) A TP point of `composed.wilson-ig-v2` opened with one component present
takes the C = 1 flash, which reads each outlet's `v`; the method provides none, so the opening is
refused `construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4)`, X10G.C15's refusal for
the pump, instead of the untyped `DomainError ... unknown_property: ['v']`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "w3"))
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
from test_w3s1_beta_point import POINT, material, register  # noqa: E402

from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)

#: T-100's top pressure (12 atm) and the generator's probe amounts (FINDING W3-WO3b-F1).
P11: Final = 1215900.0
ROUNDOFF: Final = (9.06666e-14, 1.7992e-13, -1.13687e-13, 0.0, 0.0)


@pytest.mark.parametrize("amounts", [ROUNDOFF, (1e-13, 2e-13, 0.0, 0.0, 0.0)])
def test_a_dormant_beta_opening_at_a_flowing_state(amounts: tuple[float, ...]) -> None:
    model = material()
    register(model)
    model.open(POINT, (0.0,) * 5 + (1.0, P11))
    assert model.signature(POINT) == ("FLUID",)
    with pytest.raises(DomainError, match=r"^s#xp: state_outside_domain\(s#xp\)$"):
        model.evaluate(POINT, (*amounts, 1.0, P11))


def test_a_one_component_tp_point_on_wilson_is_refused_typed() -> None:
    registry = cm._builtin_registry()
    (method,) = [
        m for m in registry.descriptors(("property_method",)) if m.id == "composed.wilson-ig-v2"
    ]
    model, _ = cm._material_of(method, cm.load_bases()[method.id]).fresh()
    (substream,) = model._compositions
    model.state_point(
        "q#tp",
        StateInputs((("n0", "n1", "n2"),), ("T", "P")),
        (("T", "temperature"), ("P", "pressure")),
        substream,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("enthalpy_flow",)),
    )
    with pytest.raises(StatePointRefusedError) as refused:
        model.open("q#tp", (0.0, 0.0, 0.4, 330.0, 9e4))
    assert refused.value.coded.as_document() == {
        "code": "construct_unavailable",
        "params": {"construct": "property:v:composed.wilson-ig-v2", "foundation": "F4-WO4"},
    }
    # three components present: the delegated flash, which needs no `v`, opens as before
    assert model.open("q#tp", (0.3, 0.3, 0.4, 330.0, 9e4)).signature
