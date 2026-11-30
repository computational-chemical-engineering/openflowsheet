"""LINE07-F6F8-FR2: the v2 identity moves the SL-20 review's F-3 and F-6 decide, and F-7.

F-3 (item 1): the v2 certificate's `unit_checks` carry v1's `bounds_and_domain.<unit>.efficiency`
(`0 < eta <= 1`, judged exactly, v1's `outside`; `verify/thermal.py` `_machine_bounds`), so a
turbine at `eta` 1.5 or 0.0 is graded `FAILED` at that check, where it was `VERIFIED` before.
FB-04's R0 move is pinned and decomposed in `tests/test_f8_v2_route.py`
(`test_fr2_f3_r0_moves_only_by_the_efficiency_row`).

F-6 (item 2; ADR 0065 D3, Amended SL-20 F-6): the v2 `configuration` source drops each instance's
and connection's `semantic_role`, `notes` and `description` and each section's `body` (ADR 0054
D2: descriptive), so changing one leaves `configuration_sha256` where it was, while a member that
selects rows or ids still moves it. The rule is written as what stays (`_INSTANCE_MEMBERS`,
`_CONNECTION_MEMBERS`, `_SECTION_MEMBERS`; DECISION F8-FR2-1: V03.A31 (a) keeps `compile/` free of
the role's name), held here equal to the v2 schema's member sets minus the descriptive ones, so a
new schema member fails until it is classed. In the v2 schema only an instance's `semantic_role`
and a connection's `notes` exist of the six descriptive members; the test feeds the others to the
(schema-free) function directly. FB-04's `model_version` move is registered in
`tests/test_f8_v2_route.py` (`test_fr2_f6_model_version_moves_only_by_the_descriptive_members`).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from test_f8_fr1 import _parameter, _public_solve
from test_f8_v2_public import _bundle

from openflowsheet.compile import structure_v2
from openflowsheet.compile.structure_v2 import configuration_sha256
from openflowsheet.run.bundle import read_artifact

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04/revision.json"

# -- F-3 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(("eta", "value"), [(1.5, -0.5), (0.0, 1.0)])
def test_f3_a_turbine_efficiency_outside_0_1_fails_its_check(
    tmp_path: Path, eta: float, value: float
) -> None:
    """Measured before: `eta` 1.5 ended `completed`, `VERIFIED`, with no efficiency row."""
    app, run = _public_solve(tmp_path, _parameter("turbine", "eta", eta), f"fr2-eta-{eta}")
    with app:
        assert (run["job_status"], run["solve_path"]) == ("completed", "v2_compiled")
        assert run["verification_status"] == "FAILED"
        certificate: dict[str, Any] = read_artifact(
            _bundle(app, run["job_id"]), "solution-certificate.json"
        )
    (row,) = [c for c in certificate["checks"] if c["id"] == "bounds_and_domain.turbine.efficiency"]
    assert (row["result"], row["value"], row["tolerance"]) == ("fail", value, 0.0)


# -- F-6 -----------------------------------------------------------------------------------------


def _fb04_sectioned() -> dict[str, Any]:
    """FB-04 with one `sections` entry (FB-04 has none), so a body and a schema can change."""
    document: dict[str, Any] = json.loads(FB04.read_text(encoding="utf-8"))
    document["sections"] = {"x.notes": {"schema": "urn:x:notes-v1", "body": {"text": "a"}}}
    return document


def _instance(document: dict[str, Any], name: str = "turbine") -> dict[str, Any]:
    (found,) = (i for i in document["instances"] if i["id"] == name)
    return found


def _connection(document: dict[str, Any], name: str = "S2") -> dict[str, Any]:
    (found,) = (c for c in document["connections"] if c["id"] == name)
    return found


Edit = Callable[[dict[str, Any]], None]

STAYS: Final[dict[str, Edit]] = {
    "instance semantic_role": lambda d: _instance(d).update(semantic_role="other"),
    "instance notes": lambda d: _instance(d).update(notes="a note"),
    "instance description": lambda d: _instance(d).update(description="a description"),
    "connection notes": lambda d: _connection(d).update(notes="a note"),
    "connection description": lambda d: _connection(d).update(description="a description"),
    "section body": lambda d: d["sections"]["x.notes"].update(body={"text": "b"}),
}
MOVES: Final[dict[str, Edit]] = {
    "section schema": lambda d: d["sections"]["x.notes"].update(schema="urn:x:notes-v2"),
    "section namespace": lambda d: d.update(sections={"x.other": d["sections"]["x.notes"]}),
    "instance model version": lambda d: _instance(d)["model"].update(version="1.0.1"),
    "instance parameter kind": lambda d: _instance(d)["parameters"]["eta"].update(kind="ratio"),
    "connection definition": lambda d: _connection(d).update(definition="steam"),
    "connection phase_assertion": lambda d: _connection(d).update(
        phase_assertion={"phases": ["LIQUID"]}
    ),
    "connection endpoint": lambda d: _connection(d)["to"].update(port="inlet_2"),
}


#: The descriptive members ADR 0065 D3 (Amended SL-20 F-6) drops, by schema object.
DESCRIPTIVE: Final = {
    "instance": {"semantic_role", "notes", "description"},
    "connection": {"semantic_role", "notes", "description"},
    "section": {"body"},
}


def _schema_members() -> dict[str, set[str]]:
    schema = json.loads(
        (ROOT / "schemas/process-revision-v2.schema.json").read_text(encoding="utf-8")
    )
    return {
        "instance": set(schema["properties"]["instances"]["items"]["properties"]),
        "connection": set(schema["$defs"]["connection"]["properties"]),
        "section": set(schema["properties"]["sections"]["additionalProperties"]["properties"]),
    }


def test_f6_the_kept_members_are_the_schema_s_minus_the_descriptive_ones() -> None:
    kept = {
        "instance": set(structure_v2._INSTANCE_MEMBERS),
        "connection": set(structure_v2._CONNECTION_MEMBERS),
        "section": set(structure_v2._SECTION_MEMBERS),
    }
    assert kept == {
        name: members - DESCRIPTIVE[name] for name, members in _schema_members().items()
    }


@pytest.mark.parametrize("name", sorted(STAYS))
def test_f6_a_descriptive_member_leaves_the_configuration_source(name: str) -> None:
    """Measured before (review F-6): a role change moved FB-04's 31a6aa2b... to 56fd3ea8..., a
    connection note to 9e13009c...."""
    base = configuration_sha256(_fb04_sectioned())
    changed = _fb04_sectioned()
    STAYS[name](changed)
    assert changed != _fb04_sectioned()
    assert configuration_sha256(changed) == base


@pytest.mark.parametrize("name", sorted(MOVES))
def test_f6_a_member_that_selects_rows_or_ids_still_moves_it(name: str) -> None:
    base = configuration_sha256(_fb04_sectioned())
    changed = _fb04_sectioned()
    MOVES[name](changed)
    assert configuration_sha256(changed) != base


def test_f6_the_rule_does_not_edit_its_input() -> None:
    document = _fb04_sectioned()
    configuration_sha256(document)
    assert document == _fb04_sectioned()
