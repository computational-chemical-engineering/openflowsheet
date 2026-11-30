"""LINE07-F6F8-FR1: the SL-20 review's must-fixes (`docs/reviews/F6F8-slice-review.md`).

F-2: a v2 construct nothing on the v2-compiled route reads is refused by the compiler's
admission with the lowering's own code (`units_v2.binding._unbuilt`): FB-04 with a LIQUID-only
`phase_assertion` on its two-phase outlet, with instance `references`, or with a `sections` entry
is refused at step 2 of the public `solve`, and no job exists.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from test_f8_v2_public import _jobs, _refusal, _variant

from openflowsheet.application.local import LocalApplication
from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2.binding import admit

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"


def _fb04() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "revision.json").read_text(encoding="utf-8"))
    return document


def _rendered(document: dict[str, Any]) -> list[str]:
    return [
        f"{coded.code}({coded.params['construct']}, {coded.params['foundation']})"
        for coded in admit(parse(document))
        if coded.code == "construct_unavailable"
    ]


# -- F-2 -----------------------------------------------------------------------------------------


def _liquid_outlet(document: dict[str, Any]) -> None:
    (outlet,) = (c for c in document["connections"] if c["id"] == "S2")
    outlet["phase_assertion"] = {"phases": ["LIQUID"]}


def _references(document: dict[str, Any]) -> None:
    (turbine,) = (i for i in document["instances"] if i["id"] == "turbine")
    turbine["references"] = ["datasheet-7"]


def _section(document: dict[str, Any]) -> None:
    document["sections"]["ext.notes"] = {"schema": "ext.notes-v1", "body": {"text": "x"}}


#: F-2's three constructs, each with the construct string `admit` refuses it with.
F2_CONSTRUCTS: Final[dict[str, tuple[Callable[[dict[str, Any]], None], str]]] = {
    "phase_assertion": (_liquid_outlet, "construct_unavailable(phase_assertion:S2, F5)"),
    "references": (_references, "construct_unavailable(references:turbine, F6)"),
    "section": (_section, "construct_unavailable(section:ext.notes, F6)"),
}


def test_f2_fb04_itself_is_admitted() -> None:
    assert admit(parse(_fb04())) == ()


@pytest.mark.parametrize("name", sorted(F2_CONSTRUCTS))
def test_f2_admit_refuses_each_construct_with_the_lowering_s_code(name: str) -> None:
    change, string = F2_CONSTRUCTS[name]
    document = copy.deepcopy(_fb04())
    change(document)
    assert _rendered(document) == [string]


@pytest.mark.parametrize("name", sorted(F2_CONSTRUCTS))
def test_f2_the_public_solve_refuses_each_construct_at_step_2_and_runs_no_job(
    tmp_path: Path, name: str
) -> None:
    """The LIQUID-only assertion on FB-04's two-phase outlet was `completed`, `VERIFIED` before."""
    change, string = F2_CONSTRUCTS[name]
    with LocalApplication.create(tmp_path / "p", project_id="f8-fr1-f2") as app:
        revision_id = _variant(app, change, f"fr1-{name.replace('_', '-')}")
        error = _refusal(lambda: app.solve(revision_id, "default"))
        assert error["code"] == "revision_not_ready"
        failed = [
            check["message"]
            for check in error["detail"]["report"]["checks"]
            if check["result"] == "FAIL"
        ]
        assert any(string in message for message in failed), (string, failed)
        assert _jobs(app) == []
