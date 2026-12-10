"""X08 registration §6, X08.A22 to A24: the decanter case (§4) on the public route.

The case is `benchmarks/x08/changeset.json` (its revision `benchmarks/x08/revision.json`), committed
to an empty project and solved under the registered default policy through the CLI's `api`
operations, in this process (the inline executor). The run the route makes is read twice: from the
bundle it writes (state, certificate: the public data), and, for what no public operation returns
(the drum's routing and the outlets' T), from the route's own `run_v2_compiled` result, taken by a
spy that returns it unchanged; the test asserts the two are the same run (equal states).

- X08.A22: VERIFIED; no phase declared in the change set; drum signature {FLUID, FLUID.2, FLUID.3};
  routing as §4's table; amounts within §5's class S; each outlet ĥ within τ_E/ṁ_port; drum and
  outlet T within 1e-8 relative of T3; Q = Q_spec exactly. The case and its checks up to the
  certificate are `tests/f6/test_std_decanter.py`'s (`decanter_revision`, `_check_case`), run here
  unpatched.
- X08.A23: |Σ ṁĥ_out − ṁĥ_feed − Q| ≤ τ_E; not alone: everything routed to `light` closes energy and
  fails A22's amounts by 20 and 36 mol/s.
- X08.A24: three mutations as test doubles at the run's converged state (the decanter's routed
  rows tie each port to the phases its assignment names, so a mutated router's ports are the
  drum's phases regrouped; the mutated feed moves the drum): the manifest's `light` and `heavy`
  swapped, a router by slot ordinal, and a feed that reads its T specification as ĥ, each failing
  A22 by the quantity printed.
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import sys
import time
from collections.abc import Iterator, Mapping
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests" / "f6"))

from test_std_decanter import (  # noqa: E402
    CASE,
    DN_DH,
    PORTS,
    ROUTED,
    _check_case,
    decanter_revision,
)
from test_v2_certificate_routing import PR_COMPONENTS, PR_MASSES  # noqa: E402

from openflowsheet.application import v2_compiled_run  # noqa: E402
from openflowsheet.application.cli import main  # noqa: E402
from openflowsheet.units_v2.routing import Assignment, Phase, Routing, route  # noqa: E402

X08: Final = ROOT / "benchmarks" / "x08"
#: §4: HO is listed last, in no substream and with no feed (design round 5, ruling 2).
COMPONENT_SET: Final = {
    "components": [
        {"id": "W", "record": "765dbd4e508162dc9092b6ef5900aa1356da6a6faac4e20fe568a5ef6f6ebaa2"},
        {"id": "H", "record": "6c56a69a486fa8dd1286da8d39b22541fcc90bdb014da41a410e57001e5c3989"},
        {"id": "HO", "record": "d904f1656dd3802431beb701700a1e4c5385bf3dbb5d4bdf648415c0250310b8"},
    ],
    "parameter_sets": ["4b1ea5b21e15e47c9649db4e9332d42622289690b2e4cbb8198792c2ba34bf76"],
}
REVISION_ID: Final = "x08-decanter-r1"
PROVENANCE: Final = {"actor": "X08-WO3", "operation": "create", "timestamp": "2026-12-09T00:00:00Z"}
CONNECTIONS: Final = {"vapor": "V", "light": "L", "heavy": "H"}


def case_revision() -> dict[str, Any]:
    """§4's case: `decanter_revision()` (feed, decanter, three sinks; Q_spec the double) with
    `cubic.pr-v1`, HO last in `component_set` and the `pr_kij` set (`revision.json`'s generator)."""
    document = decanter_revision()
    document["revision_id"] = REVISION_ID
    document["provenance"] = dict(PROVENANCE)
    document["component_set"] = json.loads(json.dumps(COMPONENT_SET))
    document["property_methods"] = {"default": "cubic.pr-v1", "overrides": []}
    return document


def case_change_set() -> dict[str, Any]:
    """`changeset.json`'s generator: one `set` per top-level member of `revision.json` (as
    FB-04's)."""
    document = case_revision()
    return {
        "edits": [
            {"operation": "set", "path": [key], "value": value}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": "x08-decanter-changeset-1",
        "new_revision_id": REVISION_ID,
    }


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _keys_and_strings(node: Any) -> Iterator[str]:
    if isinstance(node, Mapping):
        for key, value in node.items():
            yield str(key)
            yield from _keys_and_strings(value)
    elif isinstance(node, list):
        for item in node:
            yield from _keys_and_strings(item)
    elif isinstance(node, str):
        yield node


# -- A22's checks on port amounts (§5 class S), shared by the case, the counter-case, A24 -------


def amount_misses(amounts: Mapping[str, Mapping[str, float]], tau: float) -> dict[str, float]:
    """A22's amount rule on each port: `{port.quantity: error}` for every quantity outside it
    (empty when all hold). A component amount within 1e-8 relative + 3.2e-5 mol/J × τ_E, a trace
    (registered below 1e-2 of the port's total) within 1e-8 in ln; the port's total by the same
    absolute rule (the error a permuted router shows)."""
    misses: dict[str, float] = {}
    for port in PORTS:
        registered = CASE["outlets"][port]
        total = float(registered["n_total"])
        found = 0.0
        for c in PR_COMPONENTS:
            n, expected = float(amounts[port][c]), float(registered[f"n_{c}"])
            found += n
            if expected < 1e-2 * total:
                error = abs(math.log(n) - math.log(expected)) if n > 0.0 else math.inf
                bound = 1e-8
            else:
                error = abs(n - expected)
                bound = 1e-8 * abs(expected) + DN_DH * tau
            if error > bound:
                misses[f"{port}.n_{c}"] = error
        if abs(found - total) > 1e-8 * total + DN_DH * tau:
            misses[f"{port}.n_total"] = abs(found - total)
    return misses


def _mass(amounts: Mapping[str, float]) -> float:
    return sum(float(amounts[c]) * PR_MASSES[c] for c in PR_COMPONENTS)


def energy_residual(
    feed: Mapping[str, float], h_feed: float, ports: Mapping[str, tuple[Mapping[str, float], float]]
) -> float:
    """Σ ṁĥ_out − ṁĥ_feed − Q_spec (W); `ports` maps each port to (amounts, ĥ)."""
    out = sum(_mass(n) * h for n, h in ports.values())
    return out - _mass(feed) * h_feed - float(CASE["Q_spec"])


def _state_amounts(variables: Mapping[str, float], connection: str) -> dict[str, float]:
    return {c: float(variables[f"{connection}@mixed~n[{c}]"]) for c in PR_COMPONENTS}


# -- the public route ------------------------------------------------------------------------


def _cli(*argv: str) -> tuple[int, Any]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def _api(project: Path, operation: str, request: Path | Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(request, Path):
        file = project.parent / f"{operation}.json"
        file.write_text(json.dumps(request), encoding="utf-8")
        request = file
    code, document = _cli("api", operation, "--project", str(project), "--json-file", str(request))
    assert code == 0, (operation, document)
    assert isinstance(document, dict)
    return document


@pytest.fixture(scope="module")
def public_case(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """The committed change set through `api commit_change` and `api solve` (`default`) in an
    empty project; the bundle's documents and the route's run (spied, returned unchanged)."""
    project = tmp_path_factory.mktemp("x08-decanter") / "project"
    code, _ = _cli("project", "init", str(project), "--project-id", "x08-decanter")
    assert code == 0
    committed = _api(project, "commit_change", X08 / "changeset.json")
    runs: list[Any] = []
    original = v2_compiled_run.run_v2_compiled

    def spy(*arguments: Any, **keywords: Any) -> Any:
        run = original(*arguments, **keywords)
        runs.append(run)
        return run

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(v2_compiled_run, "run_v2_compiled", spy)
        started = time.perf_counter()
        solved = _api(
            project, "solve", {"revision_id": committed["revision_id"], "policy_id": "default"}
        )
        wall = time.perf_counter() - started
    artifacts = project / "jobs" / solved["job_id"] / "bundle" / "artifacts"
    (run,) = runs
    return SimpleNamespace(
        committed=committed,
        solved=solved,
        wall=wall,
        run=run,
        state=_read(artifacts / "solution-state.json"),
        certificate=_read(artifacts / "solution-certificate.json"),
    )


def _tau(certificate: Mapping[str, Any]) -> float:
    (check,) = (c for c in certificate["checks"] if c["id"] == "energy_balance.decanter")
    return float(check["tolerance"])


# -- the committed files -----------------------------------------------------------------------


def test_x08_a22_the_committed_files_are_the_case() -> None:
    """`revision.json` is `case_revision()`, `changeset.json` is `case_change_set()`, and the
    change set committed to an empty project validates READY with `revision.json`'s content hash.
    No phase is declared anywhere; HO is in `component_set` only (no substream, no feed)."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415
    from openflowsheet.revision_v2 import content_hash  # noqa: PLC0415

    revision, change_set = _read(X08 / "revision.json"), _read(X08 / "changeset.json")
    assert revision == case_revision()
    assert change_set == case_change_set()
    words = list(_keys_and_strings(change_set))
    assert not [w for w in words if "phase" in w.lower()], "a phase is declared"
    (members,) = [e["value"] for e in change_set["edits"] if e["path"] == ["component_set"]]
    assert members == COMPONENT_SET
    assert [c["id"] for c in members["components"]] == ["W", "H", "HO"]
    for definition in revision["materials"]["definitions"]:
        for substream in definition["substreams"]:
            assert substream["components"] == list(PR_COMPONENTS)
    feeds = [s["target"]["variable"] for s in revision["specifications"] if "~n[" in str(s)]
    assert feeds == ["I@mixed~n[W]", "I@mixed~n[H]"]
    elsewhere = json.dumps({k: v for k, v in revision.items() if k != "component_set"})
    assert '"HO"' not in elsewhere
    assert "[HO]" not in elsewhere
    duty = [s for s in revision["specifications"] if s["id"] == "q_decanter"]
    assert duty[0]["value"] == float(CASE["Q_spec"]) == 1155601.09751954
    change, expected, key = Change.from_change_set(change_set)
    with LocalApplication.in_memory() as app:
        committed = app.commit_change(change, expected, key)
        assert committed.status == "committed", committed
        assert committed.validation is not None
        assert committed.validation.status == "READY_FOR_SIMULATION"
        stored = app.get_revision(committed.revision_id).as_document()["value"]
    assert stored["content_hash"] == content_hash(revision)


# -- X08.A22, A23 on the public route --------------------------------------------------------


def test_x08_a22_case_on_the_public_route(public_case: SimpleNamespace) -> None:
    solved, run, state = public_case.solved, public_case.run, public_case.state
    print(
        f"\nX08 public route: commit {public_case.committed['validation']['status']}; solve "
        f"{solved['job_status']} {solved['outcome']} {solved['verification_status']} "
        f"in {public_case.wall:.1f} s"
    )
    assert public_case.committed["validation"]["status"] == "READY_FOR_SIMULATION"
    assert (solved["job_status"], solved["outcome"], solved["verification_status"]) == (
        "completed",
        "CONVERGED",
        "VERIFIED",
    )
    # the spied run is the bundle's run
    assert run.solution_state == state
    assert run.certificate.verification_status == "VERIFIED"
    # signature, routing, drum T, amounts (class S): the f6 checks, on the unpatched run
    _check_case(run)
    signatures = {p["point"]: p["signature"] for p in state["state_points"]}
    assert signatures["decanter#drum"] == "FLUID+FLUID.2+FLUID.3"
    variables = state["variables"]
    # every composition names exactly W and H
    for layout in state["material_layout"]:
        named = [s["index"][0] for s in layout["slots"] if s["field"] == "n"]
        assert named == list(PR_COMPONENTS), layout["connection"]
    assert {v.split("~n[")[1][:-1] for v in variables if "~n[" in v} == set(PR_COMPONENTS)
    tau = _tau(public_case.certificate)
    # review X08 F-6: tau_E is read from the run's own certificate, so pin it against the value
    # X08-WO3 measured at this case (docs/F6_DECISIONS.md, A22: 0.03513054025519541 W, ADR 0007
    # D2.4), else an inflated tau_E would loosen A22 and A23 unseen
    assert tau == pytest.approx(0.03513054025519541, rel=1e-12)
    amounts = {port: _state_amounts(variables, c) for port, c in CONNECTIONS.items()}
    assert amount_misses(amounts, tau) == {}
    t3 = Decimal(CASE["drum"]["T"])
    streams = {s.connection: s for s in run.certified.stream_points}
    worst_h, worst_t = 0.0, Decimal(0)
    for port, connection in CONNECTIONS.items():
        h = float(variables[f"{connection}~h"])
        bound = tau / _mass(amounts[port])
        error = abs(h - float(CASE["outlets"][port]["h_mass"]))
        t_error = abs(Decimal(streams[connection].temperature) - t3) / t3
        print(
            f"  {port}: h {h!r} J/kg (|d| {error:.3e} <= tau_E/m {bound:.3e}); "
            f"T {streams[connection].temperature!r} K (rel {t_error:.2e})"
        )
        assert error <= bound
        assert t_error <= Decimal("1e-8")
        worst_h, worst_t = max(worst_h, error / bound), max(worst_t, t_error)
    assert variables["decanter~Q[duty]"] == float(CASE["Q_spec"])
    print(
        f"  worst h error / (tau_E/m) {worst_h:.2e}; worst outlet T rel {worst_t:.2e}; "
        f"Q {variables['decanter~Q[duty]']!r} W == Q_spec"
    )


def test_x08_a23_energy_and_not_alone(public_case: SimpleNamespace) -> None:
    variables = public_case.state["variables"]
    tau = _tau(public_case.certificate)
    feed, h_feed = _state_amounts(variables, "I"), float(variables["I~h"])
    ports = {
        port: (_state_amounts(variables, c), float(variables[f"{c}~h"]))
        for port, c in CONNECTIONS.items()
    }
    residual = energy_residual(feed, h_feed, ports)
    print(f"\nX08.A23: energy residual {residual:.3e} W, tau_E {tau!r} W")
    assert abs(residual) <= tau
    # not alone: one port takes the drum (all of the feed at ĥ_D), the others nothing
    h_drum = (_mass(feed) * h_feed + float(CASE["Q_spec"])) / _mass(feed)
    nothing = dict.fromkeys(PR_COMPONENTS, 0.0)
    lumped = {"vapor": (nothing, 0.0), "light": (feed, h_drum), "heavy": (nothing, 0.0)}
    lumped_residual = energy_residual(feed, h_feed, lumped)
    misses = amount_misses({p: n for p, (n, _) in lumped.items()}, tau)
    print(f"  all to light: energy residual {lumped_residual:.3e} W; A22 misses {misses}")
    assert abs(lumped_residual) <= tau
    assert misses["vapor.n_total"] == pytest.approx(20.0, abs=1e-6)
    assert misses["heavy.n_total"] == pytest.approx(36.0532158318, abs=1e-6)


# -- X08.A24: mutations as test doubles at the converged state -------------------------------


def _drum(problem: Any, x: Any) -> tuple[Routing, Any]:
    routed = problem.compiled.routed["decanter"]
    found = problem.model.discover(routed.point, problem.point_inputs(routed.point, x))
    return routed.routing, found


def _phases(found: Any) -> list[Phase]:
    return [
        Phase(p.phase.render(), p.phase.family, p.character, p.q, 1.0 / p.v) for p in found.phases
    ]


def _ported(found: Any, assignment: Assignment) -> dict[str, dict[str, float]]:
    """The ports' amounts the routed rows give under `assignment`: each port the sum of its
    phases' amounts."""
    by_id = {p.phase.render(): p for p in found.phases}
    return {
        port: {c: sum(by_id[phase].n[k] for phase in phases) for k, c in enumerate(PR_COMPONENTS)}
        for port, phases in assignment.ports
    }


def _converged(public_case: SimpleNamespace) -> tuple[Any, Any, float]:
    run = public_case.run
    return run.problem, np.array(run.result.x, dtype=float), _tau(public_case.certificate)


def test_x08_a24_control_the_registered_router_reproduces_the_case(
    public_case: SimpleNamespace,
) -> None:
    problem, x, tau = _converged(public_case)
    routing, found = _drum(problem, x)
    assignment = route(routing, _phases(found)).assignment
    for port, phases in ROUTED.items():
        assert assignment.port(port) == phases
    assert amount_misses(_ported(found, assignment), tau) == {}


def test_x08_a24_manifest_light_heavy_swapped_fails_a22(public_case: SimpleNamespace) -> None:
    problem, x, tau = _converged(public_case)
    routing, found = _drum(problem, x)
    swapped = Routing(routing.point, routing.vapor, tuple(reversed(routing.light_to_heavy)))
    assignment = route(swapped, _phases(found)).assignment
    misses = amount_misses(_ported(found, assignment), tau)
    print(f"\nX08.A24 light/heavy swapped: {assignment.render()}; A22 misses {misses}")
    assert assignment.port("light") == ROUTED["heavy"]
    assert misses["light.n_total"] == pytest.approx(7.89, abs=5e-3)
    assert misses["heavy.n_total"] == pytest.approx(7.89, abs=5e-3)


def test_x08_a24_slot_ordinal_router_sends_the_vapour_to_light(
    public_case: SimpleNamespace,
) -> None:
    problem, x, tau = _converged(public_case)
    routing, found = _drum(problem, x)
    order = [p.id for p in _phases(found)]
    ports = tuple((port, (phase,)) for port, phase in zip(routing.ports, order, strict=True))
    ordinal = Assignment((), (), (), ports)
    misses = amount_misses(_ported(found, ordinal), tau)
    print(f"\nX08.A24 slot-ordinal router: {ordinal.render()}; A22 misses {misses}")
    assert ordinal.port("light") == ("FLUID.2",) == ROUTED["vapor"]
    assert misses["light.n_total"] > 1.0
    assert misses["vapor.n_total"] > 1.0


def test_x08_a24_t_spec_read_as_h_fails_a22(public_case: SimpleNamespace) -> None:
    """The feed reads its T specification (300 K) as ĥ (300 J/kg): the mutated run's feed ĥ, and
    with DEC-energy the drum's ĥ_D, move; A22 fails at the drum it gives."""
    problem, x, tau = _converged(public_case)
    variables = public_case.state["variables"]
    feed = _state_amounts(variables, "I")
    h_feed = float(CASE["feed"]["T"])
    h_drum = (_mass(feed) * h_feed + float(CASE["Q_spec"])) / _mass(feed)
    mutated = x.copy()
    mutated[problem.variable_ids.index("I~h")] = h_feed
    mutated[problem.variable_ids.index("decanter~x[h]")] = h_drum
    routing, found = _drum(problem, mutated)
    signature = tuple(p.phase.render() for p in found.phases)
    t3 = float(CASE["drum"]["T"])
    t_error = abs(found.temperature - t3) / t3
    failures = []
    if signature != ("FLUID", "FLUID.2", "FLUID.3"):
        failures.append(f"signature {'+'.join(signature)}")
    if t_error > 1e-8:
        failures.append(f"drum T {found.temperature!r} K (rel {t_error:.3e})")
    if len(signature) == len(routing.ports):
        misses = amount_misses(_ported(found, route(routing, _phases(found)).assignment), tau)
        failures.extend(f"{k} {v:.3e}" for k, v in misses.items())
    print(f"\nX08.A24 T read as h: h_feed {h_feed!r}, h_D {h_drum!r} J/kg; A22 fails: {failures}")
    assert failures
