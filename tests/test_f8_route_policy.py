"""LINE07-SL-18d (design note `docs/design/LINE07-SL18-route-ruling.md` §3 ruling 1, §8.2; gates G6,
G9): the route value `v2_compiled` and its registered policy `F6-compiled-v1`.

- d1: `route_admits` over the 6 offered policies x 4 routes (24 cells): `v2_compiled` admits only
  `F6-compiled-v1`, and the three v1 routes admit every offered policy but it.
- d2: project policies (ADR 0078) are judged on `v2_compiled` by the route's two necessary
  conditions (`F5-phase-contract-v3` and an `energy_check`) and are unchanged on the v1 routes.
- d3: `"default"` on `v2_compiled` resolves to `F6_COMPILED_V1`.
- d4: `policy_sha256(F6_COMPILED_V1)` is the value measured before the move to
  `orchestrator/compiled_policy.py` (F8 decision SL18d-1).
- d5: `get_solve_policy("F6-compiled-v1")` returns that document, and the project summary lists it.
- d6: a v1 corpus revision under `F6-compiled-v1` is refused `unsupported`,
  `policy_unsupported_on_route(F6-compiled-v1,<route>)`, at admission: no job is created.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any, get_args

import pytest
from t07_corpus import A02_FILES, CORPUS
from t07_jobs_support import commit

from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_records import SolvePath as RecordSolvePath
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.revision_run import SOLVE_PATHS
from openflowsheet.numerics.solve_record import EnergyCheckPolicy
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.policies import (
    APPLICATION_POLICIES,
    ROUTE_DEFAULT_POLICY,
    T06_REVISION_V2,
    V2_COMPILED_POLICIES,
    SolvePath,
    resolve_policy,
    route_admits,
)
from openflowsheet.run.manifest import policy_sha256

ROUTES: tuple[SolvePath, ...] = ("revision_eo", "legacy_eo", "revision_coupled", "v2_compiled")
V1_ROUTES = ROUTES[:3]
#: d4: `policy_sha256(F6_COMPILED_V1)` measured at 3c63504d, before the move (F8 decision SL18d-1).
#: Moved by X08-R3 (ruling 4: `specific_enthalpy` row tolerance 1e-6 J/kg); before it was
#: b65f43774381a4de66bf0db336158316051070573146e33fbcc8524199a87184. Moved by W3-R5 (W3 rulings §18:
#: `dimensionless` nominal 1.0 and row tolerance 1e-9); before it was
#: bff135dba1f525023db8e89c9010fdb7ee3211c7031f1dd5a05ed03f270dd033. Moved by F6-SAT ruling 1 (ADR
#: 0064 Amendment 11: `cycle_rule`); before it was `F6_COMPILED_V1_BEFORE_SAT_SHA256`.
F6_COMPILED_V1_SHA256 = "1cbd22c101e8ac035427bf82a626034e4afa257d6c3dc28bf21e6f49abe6bb3b"
#: F6-SATB: the document with `cycle_rule` back at `no_repeated_signature` is W3-R5's.
F6_COMPILED_V1_BEFORE_SAT_SHA256 = (
    "21cc1f669b5a9c95f065744df6de55ac6a8aa8e0ff2db7c45330fb6adc739e18"
)
#: W3R5.A1: the document with exactly the two `dimensionless` entries removed is X08-R3's.
F6_COMPILED_V1_BEFORE_W3R5_SHA256 = (
    "bff135dba1f525023db8e89c9010fdb7ee3211c7031f1dd5a05ed03f270dd033"
)


def test_the_route_enum_gains_v2_compiled_last() -> None:
    """ADR 0065 Amendment 10 part 2: appended last to every copy; `SOLVE_PATHS` (the values a
    `solve-path.json` may hold) is unchanged, since a v2-compiled bundle has none."""
    assert get_args(SolvePath) == ROUTES == get_args(RecordSolvePath)
    assert SOLVE_PATHS == V1_ROUTES


def test_d1_route_admits_the_offered_policies() -> None:
    assert sorted(APPLICATION_POLICIES) == [
        "F6-compiled-v1",
        "RRC-revision-v1",
        "T04-W12",
        "T06-revision-v2",
        "T08-ptc-v1",
        "T08-warm-v1",
    ]
    assert APPLICATION_POLICIES["F6-compiled-v1"] is F6_COMPILED_V1
    assert V2_COMPILED_POLICIES == frozenset({"F6-compiled-v1"})
    table = {
        (policy_id, route): route_admits(policy, route)
        for policy_id, policy in APPLICATION_POLICIES.items()
        for route in ROUTES
    }
    assert len(table) == 24
    expected = {
        (policy_id, route): (policy_id == "F6-compiled-v1") == (route == "v2_compiled")
        for policy_id in APPLICATION_POLICIES
        for route in ROUTES
    }
    assert table == expected
    assert sum(table.values()) == 1 + 5 * 3


def test_d1_a_listed_pair_is_refused_on_its_route_only() -> None:
    """Clause (a): admission's `POLICY_UNSUPPORTED_ON_ROUTE` pairs, passed in, refuse that pair."""
    listed: frozenset[tuple[str, SolvePath]] = frozenset({("T04-W12", "revision_eo")})
    policy = APPLICATION_POLICIES["T04-W12"]
    assert not route_admits(policy, "revision_eo", unsupported=listed)
    assert route_admits(policy, "legacy_eo", unsupported=listed)
    assert route_admits(policy, "revision_eo")


def test_d2_project_policies() -> None:
    """A project policy is admitted on `v2_compiled` iff it carries `F5-phase-contract-v3` and an
    `energy_check` (clause (b), both halves each falsified once); on the v1 routes it is unchanged
    (clause (c) names registered ids only)."""
    v2_fit = replace(F6_COMPILED_V1, policy_id="user.v2-fit")
    v1 = replace(T06_REVISION_V2, policy_id="user.v1")
    no_energy = replace(F6_COMPILED_V1, policy_id="user.no-energy", energy_check=None)
    v2_contract = replace(
        T06_REVISION_V2,
        policy_id="user.no-v3",
        energy_check=EnergyCheckPolicy(capacity_ref=2.0e3, delta_T_ref=100.0),
    )
    assert v2_contract.phase_contract != F6_COMPILED_V1.phase_contract
    assert route_admits(v2_fit, "v2_compiled")
    for policy in (v1, no_energy, v2_contract):
        assert not route_admits(policy, "v2_compiled"), policy.policy_id
    for route in V1_ROUTES:
        for policy in (v2_fit, v1, no_energy, v2_contract):
            assert route_admits(policy, route), (policy.policy_id, route)


def test_d3_default_on_v2_compiled_is_f6_compiled_v1() -> None:
    assert ROUTE_DEFAULT_POLICY["v2_compiled"] == "F6-compiled-v1"
    assert resolve_policy("default", "v2_compiled") is F6_COMPILED_V1
    assert resolve_policy("F6-compiled-v1", "v2_compiled") is F6_COMPILED_V1


def test_d4_the_move_moved_no_policy_byte() -> None:
    assert policy_sha256(F6_COMPILED_V1) == F6_COMPILED_V1_SHA256


def test_w3r5_a1_dimensionless_entries() -> None:
    """W3R5.A1 (W3 rulings §18.2): the two `dimensionless` entries, and nothing else moved."""
    assert F6_COMPILED_V1.scales["dimensionless"] == 1.0
    assert F6_COMPILED_V1.residual_tolerances["dimensionless"] == {
        "absolute": 1e-9,
        "relative": 0.0,
        "scale": 1.0,
    }
    before_sat = replace(F6_COMPILED_V1, cycle_rule="no_repeated_signature")
    assert policy_sha256(before_sat) == F6_COMPILED_V1_BEFORE_SAT_SHA256
    stripped = replace(
        before_sat,
        scales={k: v for k, v in F6_COMPILED_V1.scales.items() if k != "dimensionless"},
        residual_tolerances={
            k: v for k, v in F6_COMPILED_V1.residual_tolerances.items() if k != "dimensionless"
        },
    )
    assert policy_sha256(stripped) == F6_COMPILED_V1_BEFORE_W3R5_SHA256


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    application = LocalApplication.create(tmp_path / "p", project_id="f8-sl18d")
    yield application
    application.close()


def test_d5_get_solve_policy_and_the_project_summary(app: LocalApplication) -> None:
    view = app.get_solve_policy(policy_id="F6-compiled-v1")
    assert (view.origin, view.policy_sha256) == ("builtin", F6_COMPILED_V1_SHA256)
    assert dict(view.document) == F6_COMPILED_V1.as_document()
    listed = [entry["policy_id"] for entry in app.get_project().as_document()["solve_policies"]]
    assert "F6-compiled-v1" in listed
    assert listed == sorted(APPLICATION_POLICIES)


def _refusal(call: Any) -> dict[str, Any]:
    with pytest.raises(ApplicationError) as caught:
        call()
    return caught.value.error.as_document()


@pytest.mark.parametrize(
    ("case", "route"), [("SYN-001-nominal", "revision_eo"), (A02_FILES[0], "legacy_eo")]
)
def test_d6_f6_compiled_v1_on_a_v1_route_is_refused_before_a_job(
    app: LocalApplication, case: str, route: str
) -> None:
    revision = commit(app, CORPUS[case]())
    error = _refusal(lambda: app.solve(revision, "F6-compiled-v1"))
    assert error["code"] == "unsupported"
    assert error["message"] == f"policy_unsupported_on_route(F6-compiled-v1,{route})"
    assert error["detail"] == {"policy_id": "F6-compiled-v1", "solve_path": route}
    assert list(app.list_jobs().items) == []
