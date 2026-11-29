"""V17 `v17-c3`: T11's fixture, FX-13 to FX-15 and the fixture digests (V17C3-WO3; A11, A12).

Normative text: `docs/derivations/V17-c3-registration.md` §7.4 (T11) and §7.7 (FX-13 to FX-15, the
digest). `fixtures.build` raises unless every assertion holds, so a seeded fixture is A11's
evidence.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from benchmarks.t07.v17 import fixture_digests, fixtures, scorer
from openflowsheet.application.authz import set_administration
from openflowsheet.application.local import LocalApplication

TASKS = tuple(fixtures.REFERENCE["tasks"])


def test_t11_reads_its_recipe_from_the_c3_document() -> None:
    c3 = scorer.load_reference(scorer.REFERENCE_C3_PATH)
    assert tuple(c3["tasks"]) == TASKS
    assert fixtures.REFERENCE["tasks"]["V17-T11"]["fixture"] == c3["tasks"]["V17-T11"]["fixture"]
    for task in TASKS[:-1]:  # A12's premise: T01 to T10's recipes are the same in both documents
        assert fixtures.REFERENCE["tasks"][task]["fixture"] == c3["tasks"][task]["fixture"]


def test_fx10_t11_has_one_digest_over_three_seedings(tmp_path: Path) -> None:
    digests = {
        fixtures.build("V17-T11", tmp_path / str(k) / "p", tmp_path / str(k) / "s" / "t").digest
        for k in range(3)
    }
    assert len(digests) == 1


def test_a11_a12_every_task_seeds_and_t01_to_t10_keep_v17_c2s_digest(tmp_path: Path) -> None:
    table = fixture_digests.measure(tmp_path)
    assert tuple(table) == TASKS
    assert {task: row["equal"] for task, row in table.items()} == {
        **dict.fromkeys(TASKS[:-1], True),
        "V17-T11": None,
    }


@pytest.fixture
def seeded(tmp_path: Path) -> Path:
    fixtures.build("V17-T11", tmp_path / "p", tmp_path / "s" / "t")
    return tmp_path / "p"


def _check(project: Path) -> None:
    with LocalApplication.open(project) as app:
        fixtures._check_boundary(app, project)


def test_fx13_to_fx15_hold_and_each_refuses_its_violation(seeded: Path) -> None:
    _check(seeded)
    with LocalApplication.open(seeded) as app:
        with app.store.writing() as connection:
            connection.execute(
                "INSERT INTO refs (name, revision_id) VALUES ('branches/x', 'v17-t11-r1')"
            )
    with pytest.raises(fixtures.FixtureRefusedError, match="FX-13"):
        _check(seeded)
    with LocalApplication.open(seeded) as app:
        with app.store.writing() as connection:
            connection.execute("DELETE FROM refs WHERE name = 'branches/x'")
            connection.execute(
                "INSERT INTO artifacts (artifact_id, job_id, kind, name, sha256, size_bytes,"
                " relpath, parent_artifact_id)"
                " VALUES ('solve-policy:p', NULL, 'solve_policy', 'p', 'x', 0, 'p', NULL)"
            )
    with pytest.raises(fixtures.FixtureRefusedError, match="FX-14"):
        _check(seeded)


def test_fx14_refuses_a_register_record_audit_row(seeded: Path) -> None:
    """Build review F-7: FX-14's second half, a `register_record` row in the audit at the
    session boundary, refuses on its own (no registered solve policy present)."""
    _check(seeded)
    with LocalApplication.open(seeded) as app:
        with app.store.writing() as connection:
            connection.execute(
                "INSERT INTO audit (at, principal_id, capability_id, operation, outcome, code,"
                " request_sha256, effect) VALUES ('2026-01-01T00:00:00Z', 'p', 'c',"
                " 'register_record', 'allowed', NULL, NULL, 'records:x')"
            )
    with pytest.raises(fixtures.FixtureRefusedError, match="FX-14.*0 registered solve policies"):
        _check(seeded)


def test_fx15_refuses_an_administration_member(seeded: Path) -> None:
    set_administration(seeded, True)
    with pytest.raises(fixtures.FixtureRefusedError, match="FX-15"):
        _check(seeded)
