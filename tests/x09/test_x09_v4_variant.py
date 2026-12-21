"""X09-WO5/WO7 T5, T6 and T8 on the registered v4 (note `docs/design/X09-reactor-start.md`
§5.3, §6; registration §8 X09.R5), without the reactor environment.

- T5 `pinned_program` selects `child_cont.py` for v4 and v4 is not start-capable.
- T6 v4 is v3 with exactly §5.3's six members changed (the provisional, with its id, box and
  timeout, is the same document); `test_m02_variants.py` G6 (b) holds v3 and v4 current.
- T8 (X09.R5) through the boundary: T_lo - 1 K, T_hi + 1 K and y_inert 0.034 are `out_of_domain`
  naming `T_K`, `T_K` and `inert_min`, with no outlet.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from benchmarks.m02.g11_coverage import composition
from openflowsheet.adapters import variants
from openflowsheet.adapters.experiments.backends import pinned_program, start_capable
from openflowsheet.canonical import file_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.models.c1 import COMPONENTS
from openflowsheet.models.c1.boundary import Boundary, ReactorResult
from openflowsheet.models.c1.reactor_standin import CONVERSION, _standin_evaluation
from openflowsheet.thermo import StreamState
from openflowsheet.thermo.pr_c1 import PrC1Provider

ROOT = Path(__file__).resolve().parents[2]
VARIANT_DIR = ROOT / "src" / "openflowsheet" / "adapters" / "variants"
CHILD_CONT = ROOT / "src" / "openflowsheet" / "adapters" / "pymrm" / "child_cont.py"
PROVISIONAL = ROOT / "benchmarks" / "x09" / "variant-v4-provisional.json"
RECORD = ROOT / "benchmarks" / "x09" / "reactor-box.json"
V3_ID = "pymrm-6089593-g2-nz800-s123-v3"
V4_ID = "pymrm-6089593-g2-nz800-s123-v4"
V4 = variants.registered_variant(V4_ID)
CONTEXT = EvaluationContext(model_version="x09-wo5-v4", constants_sha256="0" * 64)
#: The centre of the box (T_in, P_in, H2/N2, y_inert) at the flow midpoint, as the record's.
CENTRE = (673.15, 1.0e7, 3.0, 0.1)
FLOW = 0.00893370162412763


def _document(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def test_t5_v4_runs_child_cont_py_and_is_not_start_capable() -> None:
    assert pinned_program(V4).script.name == "child_cont.py"
    assert not start_capable(V4)


def test_t6_v4_is_v3_with_exactly_the_six_members_of_5_3() -> None:
    v3 = _document(VARIANT_DIR / f"{V3_ID}.json")
    v4 = _document(VARIANT_DIR / f"{V4_ID}.json")
    record = _document(RECORD)["v4"]
    expected = json.loads(json.dumps(v3))
    expected["variant_id"] = V4_ID
    expected["boundary"]["hard_domain"]["T_K"] = record["T_K"]
    expected["evaluation"]["runner_sha256"] = file_sha256(CHILD_CONT)
    expected["evaluation"]["profile"] = v4["evaluation"]["profile"]
    expected["execution"]["timeout_s"] = record["timeout_s"]
    expected["accuracy"]["measured_path_independence_rel"] = record["path_independence_rel"]
    assert v4 == expected
    assert v4["evaluation"]["profile"]["id"] == "M01-S123C-v2"
    provisional = _document(PROVISIONAL)
    assert provisional["evaluation"] == v4["evaluation"]
    assert provisional["variant_id"] == f"{V4_ID}-provisional"
    assert provisional["variant_id"] not in variants.registry()
    assert provisional["execution"]["timeout_s"] == 3600


def _evaluate(inlet: StreamState) -> ReactorResult:
    boundary = Boundary(
        provider=PrC1Provider(), n_tubes=1.0, identity={}, hard_domain=variants.hard_domain(V4)
    )
    return boundary.evaluate(inlet, COMPONENTS, _standin_evaluation(CONVERSION, None, 0.0), CONTEXT)


def _inlet(temperature: float = CENTRE[0], inert: float = CENTRE[3]) -> StreamState:
    y = composition(CENTRE[2], inert)
    return StreamState(tuple(FLOW * value for value in y), temperature, CENTRE[1])


def test_t8_the_centre_is_inside() -> None:
    assert _evaluate(_inlet()).status == "ok"


@pytest.mark.parametrize(
    ("which", "prefix"),
    [("T_lo", "T_in "), ("T_hi", "T_in "), ("inert", "inert fraction below ")],
)
def test_t8_r5_outside_the_box_is_out_of_domain_naming_the_bound(which: str, prefix: str) -> None:
    low, high = V4.boundary["hard_domain"]["T_K"]
    inlet = {
        "T_lo": _inlet(temperature=low - 1.0),
        "T_hi": _inlet(temperature=high + 1.0),
        "inert": _inlet(inert=0.034),
    }[which]
    result = _evaluate(inlet)
    assert (result.status, result.code) == ("out_of_domain", "out_of_domain")
    (item,) = result.message.removeprefix("out_of_domain: ").split("; ")
    assert item.startswith(prefix)
    assert result.outlet is None
