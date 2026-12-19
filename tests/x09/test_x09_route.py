"""X09-WO3: the route cases of registration §15 row 3 (X09.A12 to A16; expectations
`benchmarks/x09/reference.json`, tolerances §7).

Each case is a v2 change set in `benchmarks/x09/` (`letdown`, `valve`, `compressor`,
`separator`.json), committed to an empty project and solved under the registered default policy
through the CLI's `api` operations, in this process. The pattern is X08's decanter case
(`tests/x08/test_decanter.py`: change-set generator, `api commit_change` and `api solve`, a spy on
`run_v2_compiled` that returns the run unchanged, the spied run asserted to be the bundle's); the
`std.flash` instance and its sinks are E-F6-10 (e)'s (`tests/f6/test_v2_certificate_routing.py`,
`_pr_revision`) on the public route. The route starts from the std seeds (F6-WO5) with the feed as
given (§9): no case override, no warm start. Outlet amounts and the certificate are the bundle's
(public); an outlet's T is the run's certified stream point (no public operation returns it).

- X09.A12: NH3 1 mol/s at TP1 through `std.flash` (Q = 0, ΔP to 101 325 Pa): `vapor` β and
  `liquid` 1 − β mol/s, T of A5; `std.valve` TP1 to 1e6 Pa: T of A6; `std.compressor`
  isentropic, η = 1, PS1's inlet to 1.5e6 Pa: T of A8; each `VERIFIED`.
- X09.A13: SEP on the five-component face (core, TP) and through `std.flash`, both as
  registered (T specification 253.15 K on `V`, ΔP 0; DECISION X09-WO3b-3) and as the closure
  X09-WO3-1 committed (the feed at 253.15 K, Q = 0, ΔP 0): β_V, x, y (11 cells) within 1e-8,
  every x_i > 0.
- X09.A14: (b) `composed.pr-c1-v1` at `std.flash` refused at admission; (c) the legacy refusals'
  tests, run here unchanged.
- X09.A15: (b) against HEOS (§7 (b) band); a miss is the outcome **mismatch**, reported, never
  hidden.
- X09.A16: F0 `scripts/corpus_identity.py --check` passes.

Regenerate the change sets with `python tests/x09/test_x09_route.py --write`.
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))

from openflowsheet.application import v2_compiled_run  # noqa: E402
from openflowsheet.application.cli import main  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records  # noqa: E402
from openflowsheet.phase import multiphase  # noqa: E402
from openflowsheet.phase.multiphase import flash_face  # noqa: E402
from x09.test_x09_pure import REL, _f, _pbeta, _rel, _tbeta  # noqa: E402

X09: Final = ROOT / "benchmarks" / "x09"
CASES: Final = ("letdown", "valve", "compressor", "separator")
ABS: Final = 1e-8  # §7 (a): β, x, y absolute
SUBSTREAM: Final = "mixed"
DEFINITION: Final = "stream"
TEMPERATURE: Final = [0, 0, 0, 1, 0, 0, 0]
PRESSURE: Final = [-1, 1, -2, 0, 0, 0, 0]
DIMENSIONLESS: Final = [0, 0, 0, 0, 0, 0, 0]
#: The C1 records (`benchmarks/m01/components.yaml`) as `benchmarks/f6/coverage-bases.yaml` lists
#: them for `composed.pr-c1-v1`; X09-WO1 binds them for `cubic.pr-v1` (§3).
RECORDS: Final = {
    "H2": "219ec7f1d4e9c48ed8efca6b5cf7a2cfbb353cf2ed8d6ea8c2658684f68735ba",
    "N2": "79e68408b1f3de4dc80c47fc271635576b4ec7e93088fed12517ef4c7f32bbd3",
    "NH3": "83fbd253f84885a6e97384c41c35db06f9200e5cae7848e8d4b335d02bb1f79f",
    "Ar": "378dfbd9d5df932d564bd1fc9ffe28478f8843d089c4823096abbcb1577c5441",
    "CH4": "9652bf6251790af134d9a00dec1f09c0fc6fa80d859e024420113904383f01c1",
}
SEP: Final = ("H2", "N2", "NH3", "Ar", "CH4")
Doc = dict[str, Any]
Records = list[tuple[str, Mapping[str, Any]]]
PROVENANCE: Final = {"actor": "X09-WO3", "operation": "create", "timestamp": "2026-12-17T00:00:00Z"}
#: §7 (b): P_sat 2 % relative, T_sat 1.0 K, Δh_vap 5 % relative.
BAND_P: Final = 0.02
BAND_T: Final = 1.0
BAND_H: Final = 0.05


def _reference() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((X09 / "reference.json").read_text(encoding="utf-8"))
    return document


@pytest.fixture(scope="module")
def nh3(m01_records: Records) -> CubicPR:
    return CubicPR(parameters_from_records([r for r in m01_records if r[0] == "NH3"]))


@pytest.fixture(scope="module")
def five(m01_records: Records) -> CubicPR:
    return CubicPR(parameters_from_records(m01_records))


# -- the cases (registration §2, §8) ------------------------------------------------------------


def _quantity(kind: str, unit: str, value: float, dimension: list[int], meaning: str) -> Doc:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": dimension,
        "meaning": meaning,
        "role": "fixed",
    }


def _instance(name: str, model: str, parameters: Mapping[str, Any], role: str) -> dict[str, Any]:
    return {
        "id": name,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _connection(name: str, source: tuple[str, str], target: tuple[str, str]) -> dict[str, Any]:
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": DEFINITION,
    }


def _fixed(name: str, target: Mapping[str, str], kind: str, unit: str, value: float) -> Doc:
    return {
        "id": name,
        "target": dict(target),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "X09 registration §2",
    }


def _feed(t: float, p: float) -> dict[str, Any]:
    return _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", t, TEMPERATURE, "inlet temperature"),
            "p_spec": _quantity("pressure", "Pa", p, PRESSURE, "inlet pressure"),
        },
        "feed",
    )


def _amounts(components: Sequence[str], n: Sequence[float]) -> list[dict[str, Any]]:
    return [
        _fixed(f"n_I_{c}", {"variable": f"I@{SUBSTREAM}~n[{c}]"}, "molar_flow", "mol/s", a)
        for c, a in zip(components, n, strict=True)
    ]


def _revision(
    name: str,
    components: Sequence[str],
    instances: list[dict[str, Any]],
    connections: list[dict[str, Any]],
    specifications: list[dict[str, Any]],
) -> dict[str, Any]:
    """A v2 revision on `cubic.pr-v1` with the C1 records: one `mat-v1` `h_mass` definition
    `stream`, one mixed substream holding `components`."""
    return {
        "schema_version": 2,
        "revision_id": f"x09-{name}-r1",
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": RECORDS[c]} for c in components],
            "parameter_sets": [],
        },
        "materials": {
            "thermal_coordinate": "h_mass",
            "definitions": [
                {
                    "id": DEFINITION,
                    "template": "mat-v1",
                    "thermal_coordinate": "h_mass",
                    "substreams": [
                        {
                            "id": SUBSTREAM,
                            "kind": "mixed",
                            "components": list(components),
                            "conserved_basis": {"preset": "true"},
                            "grids": [],
                            "attributes": [],
                        }
                    ],
                }
            ],
        },
        "reaction_sets": [],
        "property_methods": {"default": "cubic.pr-v1", "overrides": []},
        "instances": instances,
        "connections": connections,
        "specifications": specifications,
        "sections": {},
        "provenance": dict(PROVENANCE),
    }


def _flash_case(
    name: str,
    components: Sequence[str],
    n: Sequence[float],
    inlet: tuple[float, float],
    pressure_drop: float,
    closure: dict[str, Any],
) -> dict[str, Any]:
    """feed (n, inlet T, P) -> `std.flash` (ΔP, `closure`) -> sinks on `V`, `L`."""
    drum = _instance(
        "flash",
        "std.flash",
        {"pressure_drop": _quantity("pressure", "Pa", pressure_drop, PRESSURE, "pressure drop")},
        "flash",
    )
    sinks = [_instance(s, "std.sink", {}, "product_sink") for s in ("sv", "sl")]
    connections = [
        _connection("I", ("feed", "outlet"), ("flash", "inlet")),
        _connection("V", ("flash", "vapor"), ("sv", "inlet")),
        _connection("L", ("flash", "liquid"), ("sl", "inlet")),
    ]
    return _revision(
        name,
        components,
        [_feed(*inlet), drum, *sinks],
        connections,
        [*_amounts(components, n), closure],
    )


def _machine_case(name: str, unit: dict[str, Any], inlet: tuple[float, float]) -> dict[str, Any]:
    """feed (NH3 1 mol/s, inlet T, P) -> `unit` -> a sink on `O`."""
    sink = _instance("sink", "std.sink", {}, "product_sink")
    connections = [
        _connection("I", ("feed", "outlet"), (unit["id"], "inlet")),
        _connection("O", (unit["id"], "outlet"), ("sink", "inlet")),
    ]
    return _revision(
        name, ("NH3",), [_feed(*inlet), unit, sink], connections, _amounts(("NH3",), (1.0,))
    )


def _inlet(case: Mapping[str, Any]) -> tuple[float, float]:
    return _f(case["inlet"]["T_K"]), _f(case["inlet"]["P_Pa"])


def case_revision(name: str) -> dict[str, Any]:
    """The four route cases of §8 (A12, A13), from `reference.json`'s states."""
    reference = _reference()
    spec, tp1 = reference["spec"], reference["tp"]["TP1"]
    tp1_inlet = (_f(tp1["T_K"]), _f(tp1["P_Pa"]))
    if name == "letdown":  # A12: TP1 -> std.flash, Q = 0, ΔP to PH1's outlet pressure
        assert _inlet(spec["PH1"]) == tp1_inlet
        duty = _fixed("q_flash", {"variable": "flash~Q[duty]"}, "heat_rate", "W", 0.0)
        drop = tp1_inlet[1] - _f(spec["PH1"]["P_out_Pa"])
        return _flash_case(name, ("NH3",), (1.0,), tp1_inlet, drop, duty)
    if name == "valve":  # A12: TP1 -> std.valve to PH2's outlet pressure
        assert _inlet(spec["PH2"]) == tp1_inlet
        p_out = _quantity(
            "pressure", "Pa", _f(spec["PH2"]["P_out_Pa"]), PRESSURE, "outlet pressure"
        )
        return _machine_case(
            name, _instance("valve", "std.valve", {"p_spec": p_out}, "valve"), tp1_inlet
        )
    if name == "compressor":  # A12: PS1's inlet -> std.compressor, isentropic, η = 1
        p_out = _quantity(
            "pressure", "Pa", _f(spec["PS1"]["P_out_Pa"]), PRESSURE, "outlet pressure"
        )
        eta = _quantity("dimensionless", "1", 1.0, DIMENSIONLESS, "isentropic efficiency")
        unit = _instance(
            "compressor", "std.compressor", {"p_spec": p_out, "eta": eta}, "compressor"
        )
        return _machine_case(name, unit, _inlet(spec["PS1"]))
    assert name == "separator"  # A13: SEP at 253.15 K, 1e7 Pa -> std.flash, Q = 0, ΔP 0
    # The drum of an adiabatic flash at the feed's own P is the feed's equilibrium state, T =
    # 253.15 K: the registered T specification's state. The T specification itself
    # (`{derived: T}` on `V`) is `separator_t_specification` (DECISIONs X09-WO3-1, X09-WO3b-3).
    sep = reference["separator"]
    duty = _fixed("q_flash", {"variable": "flash~Q[duty]"}, "heat_rate", "W", 0.0)
    z = tuple(_f(v) for v in sep["z"])
    return _flash_case(name, SEP, z, (_f(sep["T_K"]), _f(sep["P_Pa"])), 0.0, duty)


def separator_t_specification() -> dict[str, Any]:
    """§8 A13's route case as registered: the separator with the T specification 253.15 K on
    `V` (`{derived: T}`) in place of Q = 0."""
    document = case_revision("separator")
    t = _f(_reference()["separator"]["T_K"])
    target = {"derived": "T", "version": "1.0.0", "stream": "V"}
    document["specifications"][-1] = _fixed("t_flash", target, "temperature", "K", t)
    document["revision_id"] = "x09-separator-t-r1"
    return document


def case_change_set(name: str) -> dict[str, Any]:
    """The committed change set: one `set` per top-level member of `case_revision(name)` (as
    X08's)."""
    document = case_revision(name)
    return {
        "edits": [
            {"operation": "set", "path": [key], "value": value}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": f"x09-{name}-changeset-1",
        "new_revision_id": document["revision_id"],
    }


def _dumps(document: Any) -> str:
    return json.dumps(document, indent=1) + "\n"


# -- the public route --------------------------------------------------------------------------


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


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


def _solve_public(base: Path, name: str, change_set: Path) -> SimpleNamespace:
    """`change_set` through `api commit_change` and `api solve` (`default`) in an empty project;
    the bundle's documents, the route's run and the saturation route's records (`_pure_spec`'s;
    both spied, returned unchanged)."""
    project = base / name / "project"
    project.parent.mkdir(parents=True)
    code, _ = _cli("project", "init", str(project), "--project-id", f"x09-{name}")
    assert code == 0
    committed = _api(project, "commit_change", change_set)
    runs: list[Any] = []
    pure: list[str] = []
    original, pure_spec = v2_compiled_run.run_v2_compiled, multiphase._pure_spec

    def spy(*arguments: Any, **keywords: Any) -> Any:
        run = original(*arguments, **keywords)
        runs.append(run)
        return run

    def spy_pure(*arguments: Any, **keywords: Any) -> Any:
        found = pure_spec(*arguments, **keywords)
        pure.append(found[-1])
        return found

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(v2_compiled_run, "run_v2_compiled", spy)
        patch.setattr(multiphase, "_pure_spec", spy_pure)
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
        pure=pure,
        state=_read(artifacts / "solution-state.json"),
        certificate=_read(artifacts / "solution-certificate.json"),
    )


@pytest.fixture(scope="module")
def public(tmp_path_factory: pytest.TempPathFactory) -> dict[str, SimpleNamespace]:
    base = tmp_path_factory.mktemp("x09-route")
    return {name: _solve_public(base, name, X09 / f"{name}.json") for name in CASES}


def _verified(case: SimpleNamespace, name: str) -> None:
    solved = case.solved
    print(
        f"\nX09 {name}: commit {case.committed['validation']['status']}; solve "
        f"{solved['job_status']} {solved['outcome']} {solved['verification_status']} "
        f"in {case.wall:.2f} s"
    )
    assert case.committed["validation"]["status"] == "READY_FOR_SIMULATION"
    assert (solved["job_status"], solved["outcome"], solved["verification_status"]) == (
        "completed",
        "CONVERGED",
        "VERIFIED",
    )
    # the spied run is the bundle's run
    assert case.run.solution_state == case.state
    assert case.run.certificate.verification_status == "VERIFIED"


def _on_route(case: SimpleNamespace) -> None:
    """Review N2: the v2 run took the saturation route (64-o): `pure_saturation` records."""
    assert case.pure, "no flash reached the saturation route"
    assert all(r.startswith("pure_saturation(") for r in case.pure), case.pure


def _amounts_at(case: SimpleNamespace, connection: str, components: Sequence[str]) -> list[float]:
    variables = case.state["variables"]
    return [float(variables[f"{connection}@{SUBSTREAM}~n[{c}]"]) for c in components]


def _stream(case: SimpleNamespace, connection: str) -> Any:
    (point,) = (s for s in case.run.certified.stream_points if s.connection == connection)
    return point


# -- the committed files -----------------------------------------------------------------------


@pytest.mark.parametrize("name", CASES)
def test_x09_a12_a13_the_committed_files_are_the_cases(name: str) -> None:
    """`benchmarks/x09/<name>.json` is `case_change_set(name)`; committed to an empty project it
    validates READY with `case_revision(name)`'s content hash. No phase is declared."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415
    from openflowsheet.revision_v2 import content_hash  # noqa: PLC0415

    text = (X09 / f"{name}.json").read_text(encoding="utf-8")
    assert text == _dumps(case_change_set(name))
    change_set = json.loads(text)
    assert "phase" not in json.dumps(change_set).lower().replace("phase_", "")
    change, expected, key = Change.from_change_set(change_set)
    with LocalApplication.in_memory() as app:
        committed = app.commit_change(change, expected, key)
        assert committed.status == "committed", committed
        assert committed.validation is not None
        assert committed.validation.status == "READY_FOR_SIMULATION"
        assert committed.revision_id is not None
        stored = app.get_revision(committed.revision_id).as_document()["value"]
    assert stored["content_hash"] == content_hash(case_revision(name))


# -- X09.A12 -----------------------------------------------------------------------------------


def test_x09_a12_letdown_flash(public: dict[str, SimpleNamespace], x09_reference: Doc) -> None:
    """A12 (A5's state on the route): TP1 through `std.flash`, Q = 0, to 101 325 Pa."""
    case = public["letdown"]
    _verified(case, "letdown")
    _on_route(case)
    ph1 = x09_reference["spec"]["PH1"]
    t, beta = _f(ph1["T_K"]), _f(ph1["beta"])
    (vapour,), (liquid,) = _amounts_at(case, "V", ("NH3",)), _amounts_at(case, "L", ("NH3",))
    found = {c: _stream(case, c) for c in ("V", "L")}
    print(
        f"  vapor {vapour!r} mol/s (|d| {abs(vapour - beta):.2e}), liquid {liquid!r} mol/s, T "
        f"{found['V'].temperature!r} K (rel {_rel(found['V'].temperature, t):.2e})"
    )
    assert abs(vapour - beta) <= ABS
    assert abs(liquid - (1.0 - beta)) <= ABS
    for point in found.values():
        assert _rel(point.temperature, t) <= REL
        assert point.signature == ("FLUID",)
    assert case.state["variables"]["flash~Q[duty]"] == 0.0


@pytest.mark.parametrize(("name", "state"), [("valve", "PH2"), ("compressor", "PS1")])
def test_x09_a12_valve_and_compressor(
    public: dict[str, SimpleNamespace], x09_reference: Doc, name: str, state: str
) -> None:
    """A12 (A6, A8 on the route): one phase at the outlet, T of the core state."""
    case = public[name]
    _verified(case, name)
    _on_route(case)
    t = _f(x09_reference["spec"][state]["T_K"])
    outlet = _stream(case, "O")
    print(f"  outlet T {outlet.temperature!r} K (rel {_rel(outlet.temperature, t):.2e})")
    assert _rel(outlet.temperature, t) <= REL
    assert outlet.signature == ("FLUID",)
    assert _amounts_at(case, "O", ("NH3",)) == [1.0]


def test_x09_hr1_compressor_on_declared_branches(tmp_path: Path, x09_reference: Doc) -> None:
    """W3 rulings §16 HR1.A4: the compressor case with the route's one-phase leg holding its
    root's declared branch at the returned T (a test seam: the variant V1 the ruling rejects as
    production) still ends VERIFIED: the verifier reads a held root on its branch (HR1-3). Before
    HR1 it ended CONVERGED FAILED, `state_point.compressor#isen` `claim_unbound(root)`."""
    original = multiphase._one_phase
    moved: list[tuple[int, int]] = []

    def on_branch(face: Any, z: Any, p: float, *rest: Any, **keywords: Any) -> Any:
        t, root, step = original(face, z, p, *rest, **keywords)
        values = face.evaluate(face.phase_models[0], np.array([t]), np.array([p]), z[None])
        if values.branch is not None and int(values.branch[root, 0]) >= 0:
            if int(np.count_nonzero(values.present[:, 0])) == 1:
                moved.append((root, int(values.branch[root, 0])))
            root = int(values.branch[root, 0])
        return t, root, step

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(multiphase, "_one_phase", on_branch)
        case = _solve_public(tmp_path, "compressor", X09 / "compressor.json")
    print(f"\nHR1.A4: one-root results mapped (held, branch) {moved}")
    assert (0, 2) in moved
    _verified(case, "compressor")
    t = _f(x09_reference["spec"]["PS1"]["T_K"])
    outlet = _stream(case, "O")
    assert _rel(outlet.temperature, t) <= REL
    assert outlet.signature == ("FLUID",)
    assert _amounts_at(case, "O", ("NH3",)) == [1.0]


# -- X09.A13 -----------------------------------------------------------------------------------


def _sep_misses(
    beta: float, x: Sequence[float], y: Sequence[float], sep: Mapping[str, Any]
) -> dict[str, float]:
    expected = {"beta_V": _f(sep["beta_V"])}
    expected |= {f"x_{c}": _f(v) for c, v in zip(SEP, sep["x"], strict=True)}
    expected |= {f"y_{c}": _f(v) for c, v in zip(SEP, sep["y"], strict=True)}
    found = {"beta_V": beta}
    found |= {f"x_{c}": v for c, v in zip(SEP, x, strict=True)}
    found |= {f"y_{c}": v for c, v in zip(SEP, y, strict=True)}
    assert len(found) == 11
    errors = {k: abs(found[k] - expected[k]) for k in expected}
    print(f"  SEP worst cell {max(errors, key=errors.__getitem__)} {max(errors.values()):.2e}")
    return {k: e for k, e in errors.items() if e > ABS}


def test_x09_a13_separator_core(five: CubicPR, x09_reference: Doc) -> None:
    """A13 core: TP at 253.15 K, 1e7 Pa on the five-component face, cold."""
    sep = x09_reference["separator"]
    z = [_f(v) for v in sep["z"]]
    found = flash_face(five, z, "TP", _f(sep["P_Pa"]), _f(sep["T_K"]), five.molar_masses)
    assert sorted(str(c) for c in found.characters) == ["liquid_like", "vapour_like"]
    slots = dict(zip(found.characters, found.slots, strict=True))
    total = sum(sum(s.n) for s in found.slots)
    x = np.asarray(slots["liquid_like"].n) / sum(slots["liquid_like"].n)
    y = np.asarray(slots["vapour_like"].n) / sum(slots["vapour_like"].n)
    beta = sum(slots["vapour_like"].n) / total
    assert _sep_misses(beta, list(x), list(y), sep) == {}
    assert bool(np.all(x > 0.0))


def test_x09_a13_separator_route(public: dict[str, SimpleNamespace], x09_reference: Doc) -> None:
    """A13 route: `std.flash`, T specification 253.15 K on `V`, ΔP 0."""
    case = public["separator"]
    _verified(case, "separator")
    sep = x09_reference["separator"]
    vapour, liquid = _amounts_at(case, "V", SEP), _amounts_at(case, "L", SEP)
    total = sum(vapour) + sum(liquid)
    x = [a / sum(liquid) for a in liquid]
    y = [a / sum(vapour) for a in vapour]
    assert _sep_misses(sum(vapour) / total, x, y, sep) == {}
    assert all(v > 0.0 for v in x)
    for connection in ("V", "L"):
        assert _rel(_stream(case, connection).temperature, _f(sep["T_K"])) <= REL


@pytest.fixture(scope="module")
def separator_t(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """§8 A13's route case as registered (`separator_t_specification`), solved once."""
    base = tmp_path_factory.mktemp("x09-separator-t")
    document = separator_t_specification()
    change_set = {
        "edits": [
            {"operation": "set", "path": [key], "value": value}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": "x09-separator-t-changeset-1",
        "new_revision_id": document["revision_id"],
    }
    file = base / "separator-t.json"
    file.write_text(json.dumps(change_set), encoding="utf-8")
    return _solve_public(base, "separator-t", file)


def test_x09_a13_separator_route_t_specification(
    separator_t: SimpleNamespace, x09_reference: Mapping[str, Any]
) -> None:
    """A13's route case with the registered T specification 253.15 K on `V` (`{derived: T}`),
    ΔP 0, the duty free (DECISION X09-WO3b-3): β_V, x, y within 1e-8, every x_i > 0, VERIFIED."""
    case = separator_t
    _verified(case, "separator (T specification)")
    sep = x09_reference["separator"]
    vapour, liquid = _amounts_at(case, "V", SEP), _amounts_at(case, "L", SEP)
    x = [a / sum(liquid) for a in liquid]
    y = [a / sum(vapour) for a in vapour]
    assert _sep_misses(sum(vapour) / (sum(vapour) + sum(liquid)), x, y, sep) == {}
    assert all(v > 0.0 for v in x)
    for connection in ("V", "L"):
        assert _rel(_stream(case, connection).temperature, _f(sep["T_K"])) <= REL


def test_x09_wo3b_route_derived_x_input_has_its_kind(separator_t: SimpleNamespace) -> None:
    """Regression (X09-WO3-1's `KeyError('t_flash~x[T]')` in `V2Problem.__init__`): every
    variable the compiler adds has a quantity kind in the route's topology, a derived
    specification's X input `<S>~x[X]` X's (sheet C3), so its column nominal is the policy's for
    that kind; the start holds it at its specified value (DECISION X09-WO3b-2)."""
    problem = separator_t.run.problem
    kinds = problem.topology.kinds
    assert set(problem.variable_ids) <= set(kinds)
    (derived,) = (s for s in problem.topology.specifications if s.derived is not None)
    assert (derived.target, derived.derived, kinds[derived.target]) == (
        "t_flash~x[T]",
        ("T", "V"),
        "temperature",
    )
    assert problem.column_nominal[derived.target] == float(problem.policy.scales["temperature"])
    assert separator_t.run.state()[derived.target] == derived.value


# -- X09.A14 -----------------------------------------------------------------------------------


def test_x09_a14_b_composed_pr_c1_refused_at_std_flash() -> None:
    """(b) The separator case on `composed.pr-c1-v1`: refused at admission (ADR 0065 D5
    amendment), validation INVALID with `liquid_components_excluded(std.flash, ...)`."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415

    change_set = case_change_set("separator")
    for edit in change_set["edits"]:
        if edit["path"] == ["property_methods"]:
            edit["value"] = {"default": "composed.pr-c1-v1", "overrides": []}
    change, expected, key = Change.from_change_set(change_set)
    with LocalApplication.in_memory() as app:
        committed = app.commit_change(change, expected, key)
    assert committed.validation is not None
    (check,) = (c for c in committed.validation.as_document()["checks"] if c["result"] == "FAIL")
    print(f"\nX09.A14 (b): {committed.validation.status}: {check['message']}")
    assert committed.validation.status == "INVALID"
    assert "liquid_components_excluded(std.flash, composed.pr-c1-v1)" in check["message"]


def test_x09_a14_c_legacy_refusals_unchanged() -> None:
    """(c) The legacy route's refusals: `pure_nh3_flash_unsupported` (`c1.tp_flash`) and the
    legacy verifier's `pr_liquid_regime_unsupported`, by their own tests, run unchanged."""
    tests = [
        "tests/test_m02_wo8_g7.py",
        "tests/test_m02_wo8_verifier.py",
    ]
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    print(f"\nX09.A14 (c): {done.stdout.strip().splitlines()[-1]}")
    assert done.returncode == 0, done.stdout[-2000:]


# -- X09.A15 -----------------------------------------------------------------------------------


def _band(face: CubicPR, reference: Mapping[str, Any]) -> dict[str, tuple[float, float]]:
    """Each (b) cell: (the code's PR − HEOS deviation, its band) (§7 (b))."""
    heos = reference["heos_comparison"]
    cells: dict[str, tuple[float, float]] = {}
    for state in ("SAT-P1", "SAT-P2", "SAT-P3"):
        found, _ = _pbeta(face, _f(reference["saturation"][state]["P_Pa"]), 0.0)
        cells[f"{state} T_sat"] = (found.temperature - heos[state]["T_HEOS_K"], BAND_T)
    for state in ("SAT-T1", "SAT-T2", "SAT-T3"):
        sat = reference["saturation"][state]
        t = _f(sat["T_K"])
        found, _ = _tbeta(face, t, 0.0)
        p = found.pressure
        cells[f"{state} P_sat"] = (p / heos[state]["P_HEOS_Pa"] - 1.0, BAND_P)
        values = face.evaluate("FLUID", np.array([t]), np.array([p]), np.array([[1.0]]))
        present = [r for r in range(values.present.shape[0]) if bool(values.present[r, 0])]
        dh = float(values.h.value[present[-1], 0] - values.h.value[present[0], 0])
        # HEOS's Δh_vap from the reference's PR value and its recorded ratio
        dh_heos = _f(sat["dh_vap_J_mol"]) / (1.0 + heos[state]["rel_dhvap_PR_vs_HEOS"])
        cells[f"{state} dh_vap"] = (dh / dh_heos - 1.0, BAND_H)
    return cells


def test_x09_a15_heos_band(nh3: CubicPR, x09_reference: Doc) -> None:
    """(b) P_sat, T_sat, Δh_vap against HEOS. Outcome `mismatch` when a cell misses; the test
    fails with that outcome named (§9: never hidden)."""
    cells = _band(nh3, x09_reference)
    for cell, (deviation, band) in cells.items():
        print(f"  A15 {cell}: {deviation:+.4e} (band {band})")
    missed = {c: d for c, (d, band) in cells.items() if abs(d) > band}
    assert len(cells) == 9
    assert not missed, f"X09.A15 outcome mismatch: {missed}"


# -- X09.A16 -----------------------------------------------------------------------------------


def test_x09_a16_identity() -> None:
    """F0: `scripts/corpus_identity.py --check` passes at this tree."""
    done = subprocess.run(
        [sys.executable, "scripts/corpus_identity.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    verdict = [line for line in done.stdout.splitlines() if line.startswith("F0 ")]
    print(f"\nX09.A16: {verdict}")
    assert done.returncode == 0, (done.stdout + done.stderr)[-2000:]


if __name__ == "__main__" and sys.argv[1:] == ["--write"]:
    for case_name in CASES:
        (X09 / f"{case_name}.json").write_text(_dumps(case_change_set(case_name)), "utf-8")
