"""F4-WO5c: the v2-compiled run composes through `compose_method`, so `cubic.pr-v1` is reachable
from a public run, and ADR 0063's Q9.A4 and Q9.A7 in their real-run form (line note 2026-11-30,
`docs/adr/0063-F4-property-methods.md:213-221`) written on that route.

A C = 1 run on `cubic.pr-v1` (FB-04's flowsheet on X08's W, project-imported) composes and
runs: F5-W2a admitted the single fluid model's candidates (`phase/labels.py`) and F5-W2a2 wired
the native method's flash to the phase service (`phase.flash.native_flash`, `flash_face`), so
each point opens on the FLUID chain. Until that work each Q9 test asserted the refusal
`construct_unavailable(fluid_model:single, F5-WO1)` and xfailed; the refusal is gone and every
test runs its pass condition as written (no skip hides one; F4_DECISIONS F4-WO5c)."""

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
    which raises `TypeError` on a native factory) and converges (F5-W2a2: before it the run met
    `construct_unavailable(fluid_model:single, F5-WO1)` at the compiler)."""
    import openflowsheet.application.v2_compiled_run as route  # noqa: PLC0415

    composed: list[str] = []

    def spy(method: Any, *args: Any, **kwargs: Any) -> Any:
        provider = compose_method(method, *args, **kwargs)
        composed.append(type(provider).__name__)
        return provider

    monkeypatch.setattr(route, "compose_method", spy)
    stack, (sha,) = project(x08_w())
    with gate.pinned_threads():
        found = run_v2_compiled(revision(sha), stack, F6_COMPILED_V1)
    assert composed and set(composed) == {"NativeProvider"}  # the solver's and the verifier's
    assert found.result.converged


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
    assert not isinstance(first, Coded) and not isinstance(second, Coded)
    assert bundle_v2.verify_bundle(first).ok and bundle_v2.verify_bundle(second).ok
    # the edited record is another record, so every row of W names its own record_sha256; the
    # validation class (every other member) differs in exactly that entry's origin (F5-W2a2-6)
    moved = []
    for a, b in zip(_validation(first), _validation(second), strict=True):
        assert (a["component"], a["entry"]) == (b["component"], b["entry"])
        assert (a["record_sha256"] != b["record_sha256"]) == (a["component"] == "W")
        members = sorted(
            k for k in a.keys() | b.keys() if k != "record_sha256" and a.get(k) != b.get(k)
        )
        if members:
            moved.append((a["component"], a["entry"], members, a["origin"], b["origin"]))
    assert moved == [("W", "critical_temperature", ["origin"], ["measured"], ["synthetic"])]
    state = "solution-state.json"
    floats = [_floats(read_artifact(run, state)) for run in (first, second)]
    assert [(p, f.hex()) for p, f in floats[0]] == [(p, f.hex()) for p, f in floats[1]]
    certificate = "solution-certificate.json"
    projections = [
        r0_projection({certificate: read_artifact(run, certificate)}) for run in (first, second)
    ]
    assert projections[0] == projections[1]


def test_x11_e1_an_estimated_read_is_a_notice_and_moves_nothing_else(tmp_path: Path) -> None:
    """X11.E1: two C = 1 runs on `cubic.pr-v1` from records identical but for one read entry's
    origin, [measured] against [estimated]: the estimated run's `notices` hold exactly one
    `estimated_data_read{component, entry}` for it and the measured run's none; every other
    notice, every `solution-state-v2` float and the R0 projections are bitwise equal."""
    measured = x08_w()
    entry(measured, "critical_temperature")["provenance"]["origin"] = ["measured"]
    estimated = copy.deepcopy(measured)
    entry(estimated, "critical_temperature")["provenance"]["origin"] = ["estimated"]
    first = session(measured, tmp_path / "measured")
    second = session(estimated, tmp_path / "estimated")
    assert not isinstance(first, Coded) and not isinstance(second, Coded)
    notices = [read_artifact(run, RUN_EVIDENCE_NAME)["notices"] for run in (first, second)]
    flag = {
        "code": "estimated_data_read",
        "params": {"component": "W", "entry": "critical_temperature"},
    }
    assert flag not in notices[0] and notices[1].count(flag) == 1
    assert [n for n in notices[1] if n["code"] == "estimated_data_read"] == [flag]
    assert [n for n in notices[1] if n != flag] == notices[0]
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
    assert not isinstance(found, Coded)
    (row,) = [row for row in _validation(found) if row["entry"].startswith("ideal_gas_cp")]
    assert (row["component"], row["origin"], row["derivation"]) == (
        "W",
        ["estimated"],
        "fitted",
    )


# -- F5-W2a3 ruling R2: the native run's certificate ------------------------------------------

#: The checks `unsupported` on this run at 706a2fca (F5-W2a2): phase_check at C = 1 on `single`
#: labels (ADR 0064 D7 at FLUID). R2 changes none of them; F5-W2c (DECISION F5-W2c-1) evaluates
#: them all.
UNSUPPORTED_706A2FCA: Final = frozenset(
    f"phase_admissibility.{point}.{row}"
    for point in ("feed#feed", "turbine#in", "turbine#isen")
    for row in ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
)
_ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
#: F5-W2c: the 18 rows' results by point. `feed#feed` (TP) and `turbine#in` (PH) are one-root
#: vapour points; `turbine#isen` (PS) is wet: two FLUID slots (π = 2), the middle root inactive.
PHASE_ROWS_F5_W2C: Final = {
    "feed#feed": ["pass", "pass", "pass", "not_applicable", "not_applicable", "pass"],
    "turbine#in": ["pass", "pass", "pass", "not_applicable", "pass", "pass"],
    "turbine#isen": ["pass"] * 6,
}


def test_r2_the_native_run_state_points_equal_the_verifier_bitwise(tmp_path: Path) -> None:
    """F5-W2a3 A2: `_Run.converged` settles every native point at x*, so every `state_point.*`
    check counts 0 differing floats (its signature equal: a differing one fails the check), no
    check fails, and (F5-W2c) none is unsupported: 706a2fca's 18 phase rows are evaluated and the
    run is VERIFIED."""
    found = session(x08_w(), tmp_path / "settled")
    assert not isinstance(found, Coded)
    certificate = read_artifact(found, "solution-certificate.json")
    checks = certificate["checks"]
    points = [c for c in checks if c["id"].startswith("state_point.")]
    assert [c["id"] for c in points] == [
        "state_point.feed#feed",
        "state_point.turbine#in",
        "state_point.turbine#isen",
    ]
    assert all(c["result"] == "pass" and c["value"] == 0.0 for c in points), points
    assert [c["id"] for c in checks if c["result"] == "fail"] == []
    assert [c["id"] for c in checks if c["result"] == "unsupported"] == []
    rows = {c["id"]: c for c in checks if c["id"] in UNSUPPORTED_706A2FCA}
    for point, expected in PHASE_ROWS_F5_W2C.items():
        found_rows = [rows[f"phase_admissibility.{point}.{row}"]["result"] for row in _ROWS]
        assert found_rows == expected, (point, found_rows)
    # tm* of the inactive middle root over the held ones (3.098 at F5-W2c)
    assert rows["phase_admissibility.turbine#isen.stability"]["value"] > 0.0
    assert certificate["verification_status"] == "VERIFIED"
