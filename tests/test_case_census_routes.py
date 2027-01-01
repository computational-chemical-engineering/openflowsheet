"""CENSUS: the compared column and recycle states are solved by a route that a user has.

The reference records of S03 (RC1 to RC7 and their perturbations) were made with ``solve_column``
and T06's REF-08 on the tear path. Each state is solved here from a revision through
``LocalApplication`` and compared with the committed ``ours-*.json``; every ``AGREE`` that
``benchmarks/case-census.yaml`` records for these rows is then classified again with these numbers
by the registered classifiers and tolerances. No tool runs.
"""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import HOST_PLATFORM, REPO_ROOT
from s11_column_support import column_revision
from t07_jobs_support import commit

from openflowsheet.application.local import LocalApplication
from openflowsheet.run.bundle import read_artifact

sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "spikes" / "references"))

import s03_reference_comparison as s03  # noqa: E402
import s03_references_ours as s03_ours  # noqa: E402
import s09_reference_comparison as s09  # noqa: E402
import t06_reference_comparison as t06  # noqa: E402

POLICY_ID = "T06-revision-v2"
#: The registered column states with a record of their own; PC-P is a positive control, not a case.
STATES = tuple(case for case in s03_ours.OURS_CASES if case.startswith("RC"))
NOMINAL = REPO_ROOT / "benchmarks" / "syn001" / "cases" / "SYN-001-nominal.yaml"
#: REF-08's compared duties carry the tear flowsheet's unit ids; the revision's are these.
REVISION_IDS = {"U-HEAT.Q": "heater.Q", "U-FLASH.Q": "flash.Q"}
CENSUS = yaml.safe_load((REPO_ROOT / "benchmarks" / "case-census.yaml").read_text(encoding="utf-8"))
#: The platform the committed column records were made on: there they are reproduced bit for bit.
BITWISE = HOST_PLATFORM == ("x86_64", "Linux")


@pytest.fixture(scope="module")
def app(tmp_path_factory: pytest.TempPathFactory) -> Iterator[LocalApplication]:
    application = LocalApplication.create(
        tmp_path_factory.mktemp("census") / "p", project_id="case-census-routes"
    )
    try:
        yield application
    finally:
        application.close()


def solved(app: LocalApplication, document: dict[str, Any]) -> dict[str, float]:
    """The revision committed and solved under `POLICY_ID`, `CONVERGED` and `VERIFIED`: the state
    of the job's replay bundle."""
    result = app.solve(commit(app, document), POLICY_ID)
    assert (result.job_status, result.outcome, result.error) == ("completed", "CONVERGED", None)
    assert result.verification_status == "VERIFIED"
    outputs = {output.kind: output for output in result.outputs}
    bundle = app.store.artifact(outputs["replay_bundle"].artifact_id)
    assert bundle is not None
    state = read_artifact(app.files_root / bundle.relpath, "solution-state.json")
    return dict(state["variables"])


@pytest.fixture(scope="module")
def columns(app: LocalApplication) -> dict[str, dict[str, float]]:
    """The registered quantities of every RC state, solved from its revision."""
    cases = s03_ours.load_cases()
    found = {}
    for name in STATES:
        case = cases["cases"][name]
        spec = s03_ours.column_spec(case, tuple(cases["components"]))
        state = solved(app, column_revision(spec, unit=spec.unit_id))
        found[name] = {q: s03_ours.quantity(spec, state, q) for q, _ in case["quantities"]}
    return found


@pytest.fixture(scope="module")
def nominal(app: LocalApplication) -> dict[str, float]:
    """REF-08's compared quantities, solved from SYN-001-nominal's revision."""
    state = solved(app, yaml.safe_load(NOMINAL.read_text(encoding="utf-8")))
    committed = json.loads((t06.RESULTS / "ours-REF-08.json").read_text(encoding="utf-8"))
    return {q: state[REVISION_IDS.get(q, q)] for q in committed["compared_quantities"]}


def recorded_agreements(names: tuple[str, ...]) -> set[tuple[str, str]]:
    return {
        (row["id"], item["implementation"])
        for row in CENSUS["rows"]
        if row["id"] in names
        for item in row.get("comparisons", [])
        if item["verdict"] == "AGREE"
    }


def test_the_column_states_reproduce_the_committed_records(
    columns: dict[str, dict[str, float]],
) -> None:
    """Bit for bit on x86-64 Linux; elsewhere within S03 §6's ``a_k + 1e-6 |v|``."""
    twin = s03.load_json(s03.TWIN_PATH)
    assert len(columns) == 17
    for name, quantities in columns.items():
        committed = s03.load_json(s03.RESULTS / f"ours-{name}.json")["quantities"]
        assert set(quantities) == set(committed), name
        if BITWISE:
            assert quantities == committed, name
            continue
        for q, entry in s03.twin_quantities(twin, name).items():
            bound = s03.tolerance(entry["kind"], Decimal(entry["value"]))
            assert abs(s03.dec(quantities[q]) - s03.dec(committed[q])) <= bound, (name, q)


def test_the_recorded_column_agreements_hold_from_a_revision(
    columns: dict[str, dict[str, float]],
) -> None:
    cases3 = s03.load_json(s03.CASES_PATH)
    ours = s03.load_ours(cases=cases3)
    for name in columns:
        ours[name] = {**ours[name], "quantities": columns[name]}
    live = {(r["case"], r["tool"]): r["classification"] for r in s03.compute(ours=ours)["rows"]}

    cases9 = s09.load_json(s09.CASES9_PATH)
    ours9 = s09.load_ours(cases9, cases3)
    for name in ours9:
        base = s09.inputs_case(name, cases9)
        if base in columns:
            ours9[name] = {**ours9[name], "quantities": columns[base]}
    live |= {(r["case"], r["tool"]): r["classification"] for r in s09.compute(ours=ours9)["rows"]}

    recorded = recorded_agreements(STATES)
    assert len(recorded) == 40
    assert {pair: live[pair] for pair in recorded} == dict.fromkeys(recorded, "AGREE")


def test_ref_08_from_a_revision_agrees_at_its_registered_tolerance(
    nominal: dict[str, float], tmp_path: Path
) -> None:
    """The committed record is of the tear path: the revision path meets T06 §9.4's tolerance
    against it, and both tools still agree."""
    twin = yaml.safe_load(t06.TWIN.read_text(encoding="utf-8"))
    results = Path(shutil.copytree(t06.RESULTS, tmp_path / "results"))
    record = json.loads((results / "ours-REF-08.json").read_text(encoding="utf-8"))
    registered = t06.registered(twin, "REF-08")
    assert set(registered) == set(nominal)
    for q, entry in registered.items():
        difference = Decimal(repr(nominal[q])) - Decimal(repr(record["compared_quantities"][q]))
        assert abs(difference) <= Decimal(entry["tolerance"]), q
    record["compared_quantities"] = nominal
    (results / "ours-REF-08.json").write_text(json.dumps(record), encoding="utf-8")
    live = {
        (r["fixture"], r["tool"]): r["classification"] for r in t06.compute(results=results)["rows"]
    }
    recorded = recorded_agreements(("REF-08",))
    assert len(recorded) == 2
    assert {pair: live[pair] for pair in recorded} == dict.fromkeys(recorded, "AGREE")
