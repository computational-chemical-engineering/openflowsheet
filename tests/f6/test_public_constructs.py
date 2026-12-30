"""LINE07 F6-PUB: one end-to-end test per F6 construct through the public contract.

Each case goes through `LocalApplication` (`public_support`): commit, `validate`, `solve`, the
bundle's state, and for a controller, a template and an energy connection `reproduce`. The compiled
entry admits what the public route refused (REL070N-F1), so nothing here calls `run_v2_compiled`.
"""

from __future__ import annotations

import io
import json
import sys
from collections.abc import Iterator
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Final

import pytest

TESTS: Final = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS), str(TESTS / "w3"), str(TESTS.parent / "scripts")]

import coverage_matrix as cm  # noqa: E402
import t07_mcp_support as mcp  # noqa: E402
from f8_bundle_v2_support import gate  # noqa: E402
from public_support import commit, refusals, solve  # type: ignore[import-not-found]  # noqa: E402
from template_support import Library, plant  # type: ignore[import-not-found]  # noqa: E402
from test_energy_connections import (  # type: ignore[import-not-found]  # noqa: E402
    _registered_pair,
)
from test_w3_heaters import heater_revision  # type: ignore[import-not-found]  # noqa: E402
from test_w3_signals import (  # type: ignore[import-not-found]  # noqa: E402
    _dormant,
    _pid_loop,
    _signal,
    _spec,
    _two_trains,
)

from openflowsheet.application.cli import main  # noqa: E402
from openflowsheet.application.errors import ApplicationError  # noqa: E402
from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.operations import OPERATIONS  # noqa: E402
from openflowsheet.registry import default_registry  # noqa: E402

VERIFIED: Final = ("CONVERGED", "VERIFIED", "v2_compiled")
MATCH: Final = ("exact_replay", "MATCH", ())
T_S6: Final = {"derived": "T", "version": "1.0.0", "stream": "S6"}
WILSON: Final = "composed.wilson-ig-v2"
#: Each material unit's method; `std.pid` is the controller cases'.
UNITS: Final = {
    "std.component_separator": "composed.iapws95-v1",
    "std.compressor": WILSON,
    "std.conversion_reactor": WILSON,
    "std.decanter": WILSON,
    "std.equilibrium_reactor": "cubic.pr-v1",
    "std.cstr": "cubic.pr-v1",
    "std.pfr": "cubic.pr-v1",
    "std.feed": WILSON,
    "std.flash": WILSON,
    "std.gibbs_reactor": "cubic.pr-v1",
    "std.heater": WILSON,
    "std.mixer": WILSON,
    "std.pump": WILSON,
    "std.sink": WILSON,
    "std.splitter": WILSON,
    "std.turbine": WILSON,
    "std.valve": WILSON,
}


@pytest.fixture(scope="module")
def app(tmp_path_factory: pytest.TempPathFactory) -> Iterator[LocalApplication]:
    root = tmp_path_factory.mktemp("f6pub") / "p"
    with LocalApplication.create(root, project_id="f6-pub") as found:
        yield found


def _state(run: Any) -> dict[str, float]:
    variables: dict[str, float] = run.artifact("solution-state.json")["variables"]
    return variables


# -- the units ----------------------------------------------------------------------------------


def test_every_std_unit_has_a_public_case() -> None:
    registered = {u.id for u in default_registry().descriptors(["unit_model"])}
    in_time = {"std.flash.dynamic", "std.pid.dynamic"}  # no steady mode: tests/tx
    assert {u for u in registered if u.startswith("std.")} == {*UNITS, "std.pid", *in_time}


@pytest.mark.parametrize("unit_id", UNITS)
def test_public_unit(app: LocalApplication, unit_id: str) -> None:
    """The coverage matrix's case of the unit."""
    registry, method = default_registry(), UNITS[unit_id]
    unit = next(u for u in registry.descriptors(["unit_model"]) if u.id == unit_id)
    case = cm.case_revision(
        unit, registry.resolve("property_method", method), cm.load_bases()[method]
    )
    assert solve(app, case).verdict == VERIFIED


# -- controllers --------------------------------------------------------------------------------


def test_public_controller_tracking(app: LocalApplication) -> None:
    run = solve(app, _pid_loop())
    assert run.verdict == VERIFIED
    assert _state(run)["C1~s"] == pytest.approx(515.15, abs=1e-3)
    assert run.replay() == MATCH


def test_public_controller_saturated(app: LocalApplication) -> None:
    run = solve(app, _pid_loop(out_max=1.41e7, sp=530.0))
    assert run.verdict == VERIFIED
    assert _state(run)["C2~s"] == 1.41e7
    assert _state(run)["C1~s"] < 530.0
    assert run.replay() == MATCH


# -- signals ------------------------------------------------------------------------------------


def test_public_signal_from_a_derived_probe_into_a_specification(app: LocalApplication) -> None:
    document = _two_trains()
    document["connections"].append(_signal("C1", T_S6, {"specification": "T_8"}, "temperature"))
    run = solve(app, document)
    assert run.verdict == VERIFIED
    assert _state(run)["C1~s"] == pytest.approx(515.15, abs=1e-3)


def test_public_signal_into_a_parameter(app: LocalApplication) -> None:
    """The derived T of S8 into a parameter: `sp` of a controller declared at 515.15 K. A setpoint
    far from the declared one does not verify (FINDING F6-PUB-F1)."""
    document, loop = heater_revision("V-100"), _pid_loop()
    for member in ("instances", "connections"):
        document[member] += loop[member]
    document["specifications"] = [
        {**s, "id": "T_8"} if s["id"] == "T_out" else s for s in document["specifications"]
    ]
    for spec in document["specifications"]:
        if spec["id"] == "T_8":
            spec["value"] = 515.0
    document["specifications"] += loop["specifications"]
    probe = {"derived": "T", "version": "1.0.0", "stream": "S8"}
    sink = {"instance": "P-1", "parameter": "sp"}
    document["connections"].append(_signal("C9", probe, sink, "temperature"))
    run = solve(app, document)
    assert run.verdict == VERIFIED
    state = _state(run)
    assert state["C1~s"] == pytest.approx(515.0, abs=1e-3)
    assert state["C9~s"] == pytest.approx(515.0, abs=1e-3)


def test_public_signal_into_a_fixed_kind_parameter(app: LocalApplication) -> None:
    document = heater_revision("E-101")
    sink = {"instance": "E-101", "parameter": "pressure_drop"}
    document["connections"].append(_signal("C3", {"variable": "S6~P"}, sink, "pressure"))
    run = solve(app, document)
    assert run.verdict == VERIFIED
    state = _state(run)
    assert state["C3~s"] == state["S6~P"] == state["S5~P"] / 2


# -- energy connections and templates -----------------------------------------------------------


def _joined() -> dict[str, Any]:
    specification = _spec("q", {"energy": "Q1"}, "heat_rate", "W", 1000.0)
    pair: dict[str, Any] = _registered_pair(("unit.duty", "unit2.duty"), specification)
    return pair


def test_public_energy_connection(app: LocalApplication) -> None:
    """Two `std.heater`s, whose manifest declares a heat curve, joined by `heat-v1`."""
    run = solve(app, _joined())
    assert run.verdict == VERIFIED
    assert _state(run)["Q1~Q"] == 1000.0
    checks = {c["id"]: c["result"] for c in run.artifact("solution-certificate.json")["checks"]}
    assert checks["heat_direction.Q1"] == "pass"
    assert run.replay() == MATCH


def test_public_nested_template(tmp_path: Path) -> None:
    """A template in a template; before its revisions are in the project it is refused."""
    library = Library()
    document = plant(library)
    with LocalApplication.create(tmp_path / "p", project_id="f6-pub-t") as app:
        (refused,) = refusals(app, commit(app, document))
        assert refused.startswith("template_unavailable(")
        for body in list(library.values()):
            commit(app, body)
        run = solve(app, document)
        assert run.verdict == VERIFIED
        assert "train/S1@mixed~n[H2O]" in _state(run)
        assert run.replay() == MATCH


# -- the refusals a user meets first ------------------------------------------------------------


def _with(change: str) -> dict[str, Any]:
    document = _pid_loop()
    connections, controller = document["connections"], document["instances"][-1]
    if change == "second stream":
        connections.append({**connections[0], "id": "S99"})
    elif change == "preview slot":
        document["property_methods"]["default"] = {"id": "cubic.pr-v1"}
    elif change == "unknown method":
        document["property_methods"]["default"] = "no-such-method"
    elif change == "no out":
        connections.pop()
    elif change == "sp kind":
        controller["parameters"]["sp"] = dict(controller["parameters"]["out_max"])
    elif change == "out kind":
        connections[-1]["quantity_kind"] = "pressure"
    elif change == "sunk sp kind":
        sink = {"instance": "P-1", "parameter": "sp"}
        connections.append(_signal("C9", {"variable": "S5~P"}, sink, "pressure"))
    elif change == "undeclared parameter":
        controller["parameters"]["tau_i"] = dict(controller["parameters"]["gain"])
    else:
        assert change == "fixed kind"
        sink = {"instance": "E-101", "parameter": "pressure_drop"}
        connections.append(_signal("C9", T_S6, sink, "temperature"))
    return document


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ("second stream", {"port_multiplicity_unsupported(S99, E-101.inlet)"}),
        ("unknown method", {"construct_unavailable(property_method:no-such-method, F4)"}),
        ("preview slot", {"construct_unavailable(property_methods, F6-WO5)"}),
        ("no out", {"port_unconnected(P-1, out)"}),
        ("sp kind", {"parameter_quantity_invalid(P-1, sp)"}),
        ("sunk sp kind", {"signal_kind_mismatch(C9)"}),
        ("fixed kind", {"signal_kind_mismatch(C9)"}),
        ("undeclared parameter", {"parameter_unsupported(P-1, tau_i)"}),
        (
            "out kind",
            {
                "signal_kind_mismatch(C2)",
                "parameter_quantity_invalid(P-1, out_min)",
                "parameter_quantity_invalid(P-1, out_max)",
            },
        ),
    ],
)
def test_public_refusal(app: LocalApplication, change: str, expected: set[str]) -> None:
    assert expected <= refusals(app, commit(app, _with(change)))


def test_public_refusals_of_the_controller_itself(app: LocalApplication) -> None:
    law = refusals(app, commit(app, _pid_loop(law="p")))
    assert law == {"mode_unsupported(steady, proportional_only)"}
    limits = refusals(app, commit(app, _pid_loop(out_min=2.0e9)))
    assert limits == {"parameter_quantity_invalid(P-1, out_min)"}


def test_public_refusal_of_a_dormant_probe(app: LocalApplication) -> None:
    """The amounts decide it, so the solve refuses it, not `validate`: typed, never internal."""
    revision_id = commit(app, _dormant(_pid_loop()))
    assert refusals(app, revision_id) == set()
    try:
        found = app.solve(revision_id, "default").as_document()
    except ApplicationError as error:
        found = error.error.as_document()
    assert "inactive_phase_read(C1#probe, C1#xp)" in json.dumps(found), found
    assert "internal_error" not in json.dumps(found)


# -- the bindings -------------------------------------------------------------------------------


def test_public_controller_through_the_cli(tmp_path: Path) -> None:
    with LocalApplication.create(tmp_path / "p", project_id="f6-pub-cli") as app:
        revision_id = commit(app, _pid_loop())
    request = {"revision_id": revision_id, "policy_id": "default"}
    out = io.StringIO()
    with redirect_stdout(out):
        code = main(
            ["api", "solve", "--project", str(tmp_path / "p"), "--json", json.dumps(request)]
        )
    found = json.loads(out.getvalue())
    assert (code, found["outcome"], found["verification_status"]) == (0, "CONVERGED", "VERIFIED")


def test_public_controller_through_mcp(app: LocalApplication) -> None:
    pytest.importorskip("mcp")
    revision_id = commit(app, _pid_loop())

    tool, request = (
        OPERATIONS["submit_job"].mcp_tool,
        {
            "operation": "solve",
            "idempotency_key": "f6-pub-mcp",
            "body": {"revision_id": revision_id, "policy_id": "default"},
        },
    )
    assert tool is not None

    async def body(session: Any) -> Any:
        return await mcp.call(session, tool, request)

    with gate.pinned_threads():
        is_error, submitted = mcp.in_memory(app, body)
    assert not is_error, submitted
    result = app.get_job_result(submitted["job"]["job_id"]).as_document()["run_result"]
    assert (result["outcome"], result["verification_status"]) == ("CONVERGED", "VERIFIED")
