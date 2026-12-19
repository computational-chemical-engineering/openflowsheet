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

F-7 (item 3): on `v2_compiled`, admission step 4 refuses a policy that sets a member the route
does not apply (`policies.V2_COMPILED_UNAPPLIED`) to a value other than `F6_COMPILED_V1`'s,
`unsupported`, `policy_unsupported_on_route(<id>,v2_compiled)`, the detail's `members` naming it;
no job is created. A project policy equal to `F6_COMPILED_V1` in those members is admitted and
runs. `route_admits`' 24-cell table (G6) is `tests/test_f8_route_policy.py`'s d1, unchanged.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from f8_bundle_v2_support import gate
from test_f8_fr1 import _parameter, _public_solve
from test_f8_v2_public import _bundle, _fb04_from, _jobs

from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.compile import structure_v2
from openflowsheet.compile.structure_v2 import configuration_sha256
from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.policies import (
    V2_COMPILED_UNAPPLIED,
    route_admits,
    unapplied_on_route,
)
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


# -- F-7 -----------------------------------------------------------------------------------------


def _set(member: str, value: Any) -> Callable[[dict[str, Any]], None]:
    def change(document: dict[str, Any]) -> None:
        document[member] = value

    return change


#: One value other than `F6_COMPILED_V1`'s for each member the route does not apply, each one a
#: registered policy would carry (`T08-warm-v1`'s chain; v1's other derivative path).
DIFFERING: Final[dict[str, Callable[[dict[str, Any]], None]]] = {
    "derivative_path": _set("derivative_path", "finite_difference_oracle"),
    "initializer_chain": _set("initializer_chain", ["compatible_warm_start", "traversal-G0-v1"]),
    "linear_solver": lambda d: d["linear_solver"].update(permc_spec="NATURAL"),
    "max_property_calls": _set("max_property_calls", 5000),
    "recycle": lambda d: d["recycle"].update(depth_max=4),
}


#: `F6_COMPILED_V1`'s members the v1 kind registry refuses at registration (E-X06-11c, DECISION
#: F8-SL18d-7), so a project policy that registers lacks them (as F8-1-2's test does).
V2_KIND_MEMBERS: Final = (
    ("residual_tolerances", "dimensionless"),  # W3-R5 (W3 rulings §18): a v2 kind too
    ("residual_tolerances", "entropy_flow"),
    ("residual_tolerances", "specific_enthalpy"),  # X08-R3: the row tolerance is a v2 kind too
    ("scales", "dimensionless"),
    ("scales", "entropy_flow"),
    ("scales", "power"),
    ("scales", "specific_enthalpy"),
)


def _policy(member: str | None, *, registrable: bool = False) -> dict[str, Any]:
    document = F6_COMPILED_V1.as_document()
    document["policy_id"] = f"user.f7-{member or 'equal'}".replace("_", "-")
    if member is not None:
        DIFFERING[member](document)
    if registrable:
        for name, kind in V2_KIND_MEMBERS:
            del document[name][kind]
    return document


def _resolved(document: dict[str, Any]) -> Any:
    from openflowsheet.application.admission import resolve_policies  # noqa: PLC0415
    from openflowsheet.application.job_requests import SolveBody  # noqa: PLC0415
    from openflowsheet.application.revision_run import Route  # noqa: PLC0415

    policy = SolvePolicy.from_document(document)
    body = SolveBody(revision_id="fb04", policy_id=policy.policy_id)
    return resolve_policies(Route("v2_compiled", None), body, {policy.policy_id: policy})


def test_f7_the_members_are_the_review_s_five() -> None:
    assert (
        set(DIFFERING)
        == set(V2_COMPILED_UNAPPLIED)
        == {
            "initializer_chain",
            "max_property_calls",
            "recycle",
            "derivative_path",
            "linear_solver",
        }
    )


@pytest.mark.parametrize("member", sorted(DIFFERING))
def test_f7_route_admits_judges_each_member(member: str) -> None:
    policy = SolvePolicy.from_document(_policy(member))
    assert unapplied_on_route(policy, "v2_compiled") == (member,)
    assert not route_admits(policy, "v2_compiled")
    for route in ("revision_eo", "legacy_eo", "revision_coupled"):
        assert unapplied_on_route(policy, route) == ()
        assert route_admits(policy, route)


@pytest.mark.parametrize("member", sorted(DIFFERING))
def test_f7_step_4_refuses_a_differing_member_naming_it(member: str) -> None:
    document = _policy(member)
    error = _resolved(document).as_document()
    assert error["code"] == "unsupported"
    assert error["message"] == f"policy_unsupported_on_route({document['policy_id']},v2_compiled)"
    assert error["detail"] == {
        "policy_id": document["policy_id"],
        "solve_path": "v2_compiled",
        "members": [member],
    }


def test_f7_step_4_admits_a_policy_equal_in_the_five_members() -> None:
    document = _policy(None)
    assert unapplied_on_route(SolvePolicy.from_document(document), "v2_compiled") == ()
    policy, _ = _resolved(document)
    assert policy.as_document() == document


#: A project policy's `linear_solver` is refused at registration unless it is the registered one
#: (`solve_policy_invalid`, ADR 0004 D1), so the public route never sees it differ.
REGISTRABLE: Final = sorted(set(DIFFERING) - {"linear_solver"})


def test_f7_a_differing_linear_solver_never_registers(tmp_path: Path) -> None:
    with LocalApplication.create(tmp_path / "p", project_id="f8-fr2-f7") as app:
        with pytest.raises(ApplicationError) as caught:
            app.register_solve_policy(
                policy=_policy("linear_solver", registrable=True), idempotency_key="f7-ls"
            )
    assert "solve_policy_invalid" in caught.value.error.as_document()["message"]


def test_f7_a_policy_without_the_route_s_conditions_names_no_member() -> None:
    """`T08-warm-v1` differs in `initializer_chain` but lacks contract v3 and `energy_check`: it
    is refused for those, with the detail it had before F-7."""
    from openflowsheet.orchestrator.policies import T08_WARM_V1  # noqa: PLC0415

    assert T08_WARM_V1.initializer_chain != F6_COMPILED_V1.initializer_chain
    assert unapplied_on_route(T08_WARM_V1, "v2_compiled") == ()
    assert not route_admits(T08_WARM_V1, "v2_compiled")


@pytest.mark.parametrize("member", REGISTRABLE)
def test_f7_the_public_solve_refuses_a_differing_member_with_no_job(
    tmp_path: Path, member: str
) -> None:
    """Measured before (review F-7): such a policy was admitted, and the bundle recorded it as
    applied."""
    policy = _policy(member, registrable=True)
    with LocalApplication.create(tmp_path / "p", project_id="f8-fr2-f7") as app:
        registered = app.register_solve_policy(policy=policy, idempotency_key=f"f7-{member}")
        assert registered.as_document()["status"] == "registered", registered
        revision_id = _fb04_from(app)
        with pytest.raises(ApplicationError) as caught:
            app.solve(revision_id, policy["policy_id"])
        assert _jobs(app) == []
    error = caught.value.error.as_document()
    assert error["code"] == "unsupported"
    assert error["message"] == f"policy_unsupported_on_route({policy['policy_id']},v2_compiled)"
    assert error["detail"]["members"] == [member]


def test_f7_the_public_solve_admits_a_policy_equal_in_the_five_members(tmp_path: Path) -> None:
    """Admitted: a job exists. The registrable form lacks the v2 kinds, so the run then ends
    typed at the run's own refusal (F8-1-2's), which names no member."""
    policy = _policy(None, registrable=True)
    with LocalApplication.create(tmp_path / "p", project_id="f8-fr2-f7") as app:
        registered = app.register_solve_policy(policy=policy, idempotency_key="f7-equal")
        assert registered.as_document()["status"] == "registered", registered
        revision_id = _fb04_from(app)
        with gate.pinned_threads():
            run = app.solve(revision_id, policy["policy_id"]).as_document()
        assert len(_jobs(app)) == 1
    assert (run["job_status"], run["solve_path"]) == ("failed", "v2_compiled")
    assert "members" not in run["error"]["detail"]
    assert run["error"]["detail"]["missing"].startswith("policy carries no scales[")
