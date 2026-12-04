"""F4-WO5c: the v2-compiled run composes through `compose_method`, so `cubic.pr-v1` is reachable
from a public run, and ADR 0063's Q9.A4 and Q9.A7 in their real-run form (line note 2026-11-30,
`docs/adr/0063-F4-property-methods.md:213-221`) written on that route.

A C = 1 run on `cubic.pr-v1` (FB-04's flowsheet on X08's W, project-imported) composes, then
meets `construct_unavailable(fluid_model:single, F5-WO1)` at its first point: a v2-compiled run
opens each point with the method's candidates and `phase.labels.candidates_of` admits no single
fluid model (`phase/labels.py:36-45`). F5-W2a lifts it. Until that merge each Q9 test asserts
that exact refusal and then xfails; after it the refusal is gone and the test runs its pass
condition as written (no skip hides one; F4_DECISIONS F4-WO5c)."""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import pytest
from f8_bundle_v2_support import gate

from openflowsheet.application.revision_run import run_v2_compiled_session
from openflowsheet.application.v2_compiled_run import run_v2_compiled
from openflowsheet.methods.native import compose_method
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers import legacy
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry.tokens import Coded
from openflowsheet.run import bundle_v2
from openflowsheet.run.bundle import read_artifact
from openflowsheet.run.evidence import RUN_EVIDENCE_NAME
from openflowsheet.run.identity import r0_projection
from openflowsheet.units_v2.compile import CompileRefusedError
from openflowsheet.verify.verdict import CheckPolicy

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final = ROOT / "benchmarks/f5/fb04/revision.json"
#: The refusal a C = 1 run on `cubic.pr-v1` meets before the F5-W2a merge.
TODAY: Final = Coded(
    "construct_unavailable", {"construct": "fluid_model:single", "foundation": "F5-WO1"}
)
CLOSES: Final = "closes after the F5-W2a merge (single-fluid discovery, phase/labels.py:36-45)"


def x08_w() -> dict[str, Any]:
    """X08's W as the legacy importer builds it (the identity projection)."""
    profile = legacy.profile_named("x08")
    imported = legacy.import_file(profile, (ROOT / profile.file).read_bytes())
    return copy.deepcopy(dict(imported.records[0].record))


def entry(record: dict[str, Any], prop: str) -> dict[str, Any]:
    (found,) = [item for item in record["entries"] if item["property"] == prop]
    return found


def revision(record_sha: str) -> dict[str, Any]:
    """FB-04's flowsheet (feed, turbine, sink) on `cubic.pr-v1` with one component W."""
    text = FB04.read_text(encoding="utf-8").replace('"H2O"', '"W"').replace("[H2O]", "[W]")
    document: dict[str, Any] = json.loads(text)
    document["property_methods"] = {"default": "cubic.pr-v1", "overrides": []}
    document["component_set"]["components"] = [{"id": "W", "record": record_sha}]
    return document


def project(*records: Mapping[str, Any]) -> tuple[StoreStack, list[str]]:
    """A stack whose project store holds `records` (project-imported) over the legacy store."""
    store = RecordStore.in_memory()
    shas = [store.add(record)[0] for record in records]
    return StoreStack(store, LegacyStore(legacy.available_records)), shas


def session(record: Mapping[str, Any], directory: Path) -> Path | Coded:
    """The bundle of a v2-compiled session on `record`, or the run's one refusal."""
    stack, (sha,) = project(record)
    try:
        with gate.pinned_threads():
            run_v2_compiled_session(
                revision(sha),
                directory,
                run_id=directory.name,
                store=stack,
                policy=F6_COMPILED_V1,
                check_policy=CheckPolicy(),
                policy_requested=F6_COMPILED_V1.policy_id,
            )
    except CompileRefusedError as refused:
        (coded,) = refused.refusals
        return coded
    return directory


def _floats(value: Any) -> list[tuple[str, float]]:
    """Every float of a document with its path, in document order."""
    if isinstance(value, float):
        return [("", value)]
    if isinstance(value, Mapping):
        return [(f"/{k}{p}", f) for k, v in value.items() for p, f in _floats(v)]
    if isinstance(value, list):
        return [(f"/{i}{p}", f) for i, v in enumerate(value) for p, f in _floats(v)]
    return []


def _validation(bundle: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = read_artifact(bundle, RUN_EVIDENCE_NAME)["validation"][
        "entries"
    ]
    return entries


# -- the route --------------------------------------------------------------------------------


def test_the_v2_route_composes_cubic_through_compose_method(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The run composes `cubic.pr-v1` by `compose_method` (before F4-WO5c it called `compose`,
    which raises `TypeError` on a native factory) and then meets today's refusal at the compiler,
    `construct_unavailable(fluid_model:single, F5-WO1)`."""
    import openflowsheet.application.v2_compiled_run as route  # noqa: PLC0415

    composed: list[str] = []

    def spy(method: Any, *args: Any, **kwargs: Any) -> Any:
        provider = compose_method(method, *args, **kwargs)
        composed.append(type(provider).__name__)
        return provider

    monkeypatch.setattr(route, "compose_method", spy)
    stack, (sha,) = project(x08_w())
    with pytest.raises(CompileRefusedError) as refused:
        run_v2_compiled(revision(sha), stack, F6_COMPILED_V1)
    assert composed == ["NativeProvider"]
    assert refused.value.refusals == (TODAY,)


# -- Q9.A4 and Q9.A7, real-run form -----------------------------------------------------------


def test_q9_a4_origin_moves_only_the_validation_class(tmp_path: Path) -> None:
    """Q9.A4: two C = 1 runs on `cubic.pr-v1` from project-imported records identical but for
    one entry's `origin` (measured to synthetic): their validation classes differ in exactly
    that entry's `origin`, every float of `solution-state-v2` is bitwise equal, and the
    certificates' R0 projections are bitwise equal."""
    measured = x08_w()
    entry(measured, "critical_temperature")["provenance"]["origin"] = ["measured"]
    synthetic = copy.deepcopy(measured)
    entry(synthetic, "critical_temperature")["provenance"]["origin"] = ["synthetic"]
    first = session(measured, tmp_path / "measured")
    second = session(synthetic, tmp_path / "synthetic")
    if isinstance(first, Coded) or isinstance(second, Coded):
        assert (first, second) == (TODAY, TODAY)
        pytest.xfail(f"Q9.A4 {CLOSES}")
    assert bundle_v2.verify_bundle(first).ok and bundle_v2.verify_bundle(second).ok
    moved = [
        (a["component"], a["entry"], a["origin"], b["origin"])
        for a, b in zip(_validation(first), _validation(second), strict=True)
        if a != b
    ]
    assert moved == [("W", "critical_temperature", ["measured"], ["synthetic"])]
    state = "solution-state.json"
    floats = [_floats(read_artifact(run, state)) for run in (first, second)]
    assert [(p, f.hex()) for p, f in floats[0]] == [(p, f.hex()) for p, f in floats[1]]
    certificate = "solution-certificate.json"
    projections = [
        r0_projection({certificate: read_artifact(run, certificate)}) for run in (first, second)
    ]
    assert projections[0] == projections[1]


def test_q9_a7_a_fitted_cp_entry_reports_its_inputs_origin(tmp_path: Path) -> None:
    """Q9.A7: a record whose ideal-gas c_p entry is `derivation: fitted` from inputs of origin
    {estimated} reports origin {estimated}, derivation `fitted`."""
    record = x08_w()
    cp = entry(record, "ideal_gas_cp")
    cp["provenance"] = {
        **cp["provenance"],
        "origin": ["estimated"],
        "derivation": "fitted",
        "inputs": [{"scheme": "file", "sha256": "0" * 64, "path": "estimated/cp-fit-input.csv"}],
    }
    found = session(record, tmp_path / "fitted")
    if isinstance(found, Coded):
        assert found == TODAY
        pytest.xfail(f"Q9.A7 {CLOSES}")
    (row,) = [row for row in _validation(found) if row["entry"].startswith("ideal_gas_cp")]
    assert (row["component"], row["origin"], row["derivation"]) == (
        "W",
        ["estimated"],
        "fitted",
    )
