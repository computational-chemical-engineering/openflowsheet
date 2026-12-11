"""W3-WO5 (W3.1a §14 row 5): `cubic.pr-v1` on the five W3 records, selectable from a v2 revision on
the public route (X01), and its PR-liquid behaviour at the case's registered states (X09).

Each check is a small revision built from W3.1a §2's specifications (no recycle, reactor or
separator: those are W3-WO2 to WO4): its `component_set` is the five records of profile `w3`
(`records/legacy_index.json`, no parameter set: k_ij = 0 for every pair), one material definition
with the five components, `property_methods.default` `cubic.pr-v1`. Feeds sit at the registered
(T, P, n) of `benchmarks/w3/reference.json` `streams` (zero amounts specified as 0). Each revision
is committed to an empty project and solved under the `default` policy through the CLI's `api`
operations, as `tests/x08/test_decanter.py` runs X08; the outlet T and the opened phases are read
from the route's own run (a spy that returns it unchanged), whose state is the bundle's.

- VCM.A9: `std.mixer` of 3 and 16 (inlets in that order) gives T4; `std.valve` 9 -> 10 (12 atm)
  gives T10; each within 1e-8 relative (W3.1a §6).
- VCM.A10: `std.pump` (`isentropic`, η = 1) 4 -> 26 atm gives T5 and the work, each within 1e-8
  relative (+ τ_E for the work, §6's duty row).
- VCM.A11: at the single-phase streams built here (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16) the stream
  point opens one phase that carries the whole amount (β exact 0 or 1) under a single-phase label;
  8 and 10 among them. Streams 11, 12, 14, 15 (saturated, separator outlets) are with W3-WO6.
  Run with `-s` for the measured differences.
"""

from __future__ import annotations

import contextlib
import io
import json
import time
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import pytest

from openflowsheet.application import v2_compiled_run
from openflowsheet.application.cli import main

ROOT: Final = Path(__file__).resolve().parents[2]
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/reference.json").read_text(encoding="utf-8")
)
STREAMS: Final = {int(s["stream"]): s for s in REF["streams"]}
IDS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
#: The five component records of profile `w3` (`records/legacy_index.json`), in Table 2.7's order.
RECORDS: Final = {
    "C2H4": "e0deaeb69b2227639dd4718aaa46f6cd26246323d6310735680386df4c197353",
    "Cl2": "a1cd2c3ec28e4880e7d056751a99e99f8979fe7bc6cf858b1d785588096e993e",
    "EDC": "55dbd8e0343bbc76c255ec0181d3c59fc53e4790ce9055ae51438a0ce0464acc",
    "VC": "609b5cfe65f773cb429ee6d81f0ac8df028e3127d1d30a6ec70e0f7b398116b0",
    "HCl": "fb2c3a0ef7910631371aa531a1ff864fef100ee1cdcb8a0dc38c68ceac97a12a",
}
DEFINITION: Final = "vcm"
SUBSTREAM: Final = "mixed"
ATM: Final = 101325.0
#: W3.1a §6: T and duties 1e-8 relative (duties + τ_E).
RELATIVE: Final = Decimal("1e-8")
#: The single-phase streams of A11 this work order builds; the rest are W3-WO6's.
SINGLE_PHASE: Final = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16)
WITH_WO6: Final = (11, 12, 14, 15)


# -- the revisions ---------------------------------------------------------------------------


def _quantity(kind: str, unit: str, value: float, dimension: list[int], meaning: str) -> dict:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": dimension,
        "meaning": meaning,
        "role": "fixed",
    }


def _pressure(value: float, meaning: str) -> dict[str, Any]:
    return _quantity("pressure", "Pa", value, [-1, 1, -2, 0, 0, 0, 0], meaning)


def _instance(ident: str, model: str, role: str, parameters: Mapping[str, Any]) -> dict:
    return {
        "id": ident,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _connection(ident: str, source: tuple[str, str], target: tuple[str, str]) -> dict:
    return {
        "id": ident,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": DEFINITION,
    }


def _feed(
    stream: int, components: tuple[str, ...] = IDS
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """`std.feed` `f<stream>` at the registered (T, P) of `stream`, and its amounts of
    `components` (mol/s, the registered doubles; zeros as 0) on connection `S<stream>`."""
    row = STREAMS[stream]
    parameters = {
        "t_spec": _quantity(
            "temperature",
            "K",
            float(row["T_K"]),
            [0, 0, 0, 1, 0, 0, 0],
            f"stream {stream} T (W3 reference.json)",
        ),
        "p_spec": _pressure(float(row["P_Pa"]), f"stream {stream} P (W3 reference.json)"),
    }
    amounts = [
        {
            "id": f"n_{stream}_{c}",
            "target": {"variable": f"S{stream}@{SUBSTREAM}~n[{c}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": float(row["n_mol_s"][c]),
            "tolerance": {"absolute": 1e-09},
            "role": "fixed",
            "provenance": f"W3.1a §2, stream {stream} (benchmarks/w3/reference.json)",
        }
        for c in components
    ]
    return _instance(f"f{stream}", "std.feed", "feed", parameters), amounts


def _sink(stream: int) -> dict[str, Any]:
    return _instance(f"k{stream}", "std.sink", "product_sink", {})


def revision(
    ident: str,
    instances: list[dict[str, Any]],
    connections: list[dict[str, Any]],
    specifications: list[dict[str, Any]],
    components: tuple[str, ...] = IDS,
) -> dict[str, Any]:
    """A v2 revision on the five W3 records with `cubic.pr-v1` (W3.1a §3), its one material
    definition carrying `components` (all five unless a check says otherwise)."""
    return {
        "schema_version": 2,
        "revision_id": ident,
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": RECORDS[c]} for c in IDS],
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
        "provenance": {
            "actor": "W3-WO5",
            "operation": "create",
            "timestamp": "2026-12-11T00:00:00Z",
        },
    }


def mixer_revision() -> dict[str, Any]:
    """VCM.A9, junction 3 + 16: two feeds -> `std.mixer` (inlets 3 then 16; outlet P the first
    inlet's, 1.5 atm; adiabatic) -> sink."""
    f3, n3 = _feed(3)
    f16, n16 = _feed(16)
    mixer = _instance("mix", "std.mixer", "mixer", {})
    return revision(
        "w3-wo5-mixer",
        [f3, f16, mixer, _sink(4)],
        [
            _connection("S3", ("f3", "outlet"), ("mix", "inlet")),
            _connection("S16", ("f16", "outlet"), ("mix", "inlet")),
            _connection("S4", ("mix", "outlet"), ("k4", "inlet")),
        ],
        [*n3, *n16],
    )


def valve_revision() -> dict[str, Any]:
    """VCM.A9, valve 9 -> 10: feed 9 -> `std.valve` (p_spec 12 atm, isenthalpic) -> sink."""
    f9, n9 = _feed(9)
    valve = _instance("vlv", "std.valve", "valve", {"p_spec": _pressure(12 * ATM, "12 atm")})
    return revision(
        "w3-wo5-valve",
        [f9, valve, _sink(10)],
        [
            _connection("S9", ("f9", "outlet"), ("vlv", "inlet")),
            _connection("S10", ("vlv", "outlet"), ("k10", "inlet")),
        ],
        n9,
    )


def pump_revision(components: tuple[str, ...] = IDS) -> dict[str, Any]:
    """VCM.A10, P-100: feed 4 -> `std.pump` (`isentropic`, η = 1, p_spec 26 atm) -> sink, the
    material definition carrying `components`."""
    f4, n4 = _feed(4, components)
    parameters = {
        "p_spec": _pressure(26 * ATM, "26 atm"),
        "eta": _quantity("dimensionless", "1", 1.0, [0] * 7, "η = 1 (W3.1a §12 Q1)"),
        "work_model": "isentropic",
    }
    pump = _instance("pump", "std.pump", "pump", parameters)
    return revision(
        "w3-wo5-pump",
        [f4, pump, _sink(5)],
        [
            _connection("S4", ("f4", "outlet"), ("pump", "inlet")),
            _connection("S5", ("pump", "outlet"), ("k5", "inlet")),
        ],
        n4,
        components,
    )


def feeds_revision() -> dict[str, Any]:
    """VCM.A11, the vapour streams 1, 2, 6, 7, 8: each a feed at its registered state -> sink."""
    instances, connections, specifications = [], [], []
    for stream in (1, 2, 6, 7, 8):
        feed, amounts = _feed(stream)
        instances += [feed, _sink(stream)]
        connections.append(
            _connection(f"S{stream}", (f"f{stream}", "outlet"), (f"k{stream}", "inlet"))
        )
        specifications += amounts
    return revision("w3-wo5-feeds", instances, connections, specifications)


CASES: Final = {
    "mixer": mixer_revision,
    "valve": valve_revision,
    # DECISION W3-WO5-3: P-100 on a material definition of EDC alone (stream 4 is pure EDC); the
    # five-component form (W3-WO5-F1, resolved by W3-R1-7) is compared against it below.
    "pump": lambda: pump_revision(("EDC",)),
    "feeds": feeds_revision,
}


# -- the public route --------------------------------------------------------------------------


def _cli(*argv: str) -> tuple[int, Any]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def _api(project: Path, operation: str, request: Mapping[str, Any]) -> dict[str, Any]:
    file = project.parent / f"{operation}.json"
    file.write_text(json.dumps(request), encoding="utf-8")
    code, document = _cli("api", operation, "--project", str(project), "--json-file", str(file))
    assert code == 0, (operation, document)
    assert isinstance(document, dict)
    return document


def change_set(document: Mapping[str, Any]) -> dict[str, Any]:
    """One `set` per top-level member of `document` (as X08's `changeset.json`)."""
    return {
        "edits": [
            {"operation": "set", "path": [key], "value": value}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": f"{document['revision_id']}-changeset-1",
        "new_revision_id": document["revision_id"],
    }


def _public(root: Path, document: Mapping[str, Any]) -> SimpleNamespace:
    project = root / "project"
    code, _ = _cli("project", "init", str(project), "--project-id", str(document["revision_id"]))
    assert code == 0
    committed = _api(project, "commit_change", change_set(document))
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
    assert len(runs) == 1, solved["error"]
    (run,) = runs
    state = json.loads((artifacts / "solution-state.json").read_text(encoding="utf-8"))
    return SimpleNamespace(committed=committed, solved=solved, wall=wall, run=run, state=state)


@pytest.fixture(scope="module")
def public(tmp_path_factory: pytest.TempPathFactory) -> dict[str, SimpleNamespace]:
    return {
        name: _public(tmp_path_factory.mktemp(f"w3-wo5-{name}"), build())
        for name, build in CASES.items()
    }


def _points(case: SimpleNamespace) -> dict[str, Any]:
    return {p.connection: p for p in case.run.certified.stream_points}


def _rel(value: float, reference: str) -> Decimal:
    expected = Decimal(reference)
    return abs(Decimal(value) - expected) / abs(expected)


# -- X01: selectable -------------------------------------------------------------------------


def test_the_records_are_profile_w3s_in_the_legacy_index() -> None:
    index = json.loads((ROOT / "src/openflowsheet/records/legacy_index.json").read_text())
    (entry,) = [f for f in index["files"] if f["profile"] == "w3"]
    assert entry["path"] == "benchmarks/w3/components.yaml"
    found = {r["id"]: r["sha256"] for r in entry["records"]}
    assert found == RECORDS
    assert [r["record_type"] for r in entry["records"]] == ["component"] * 5


@pytest.mark.parametrize("name", list(CASES))
def test_x01_cubic_pr_on_the_w3_records_runs_on_the_public_route(
    public: dict[str, SimpleNamespace], name: str
) -> None:
    case = public[name]
    solved = case.solved
    print(
        f"\n{name}: commit {case.committed['validation']['status']}; solve {solved['job_status']} "
        f"{solved['outcome']} {solved['verification_status']} in {case.wall:.1f} s"
    )
    assert case.committed["validation"]["status"] == "READY_FOR_SIMULATION"
    assert (solved["job_status"], solved["outcome"], solved["verification_status"]) == (
        "completed",
        "CONVERGED",
        "VERIFIED",
    )
    assert case.run.solution_state == case.state
    failing = sorted(c.id for c in case.run.certificate.checks if c.result != "pass")
    assert case.run.certificate.verification_status == "VERIFIED", failing


def test_x01_the_pump_on_the_five_component_definition(
    tmp_path: Path, public: dict[str, SimpleNamespace]
) -> None:
    """W3-R1-7 (G6): P-100 on the five-component definition (stream 4 carries four exact zeros,
    so `pump#in`'s S row reads ∂s/∂n_j at n_j = +0.0) is VERIFIED, with T5 and the work equal to
    the EDC-only run's (W3-WO5-3) within 1e-12 relative."""
    case = _public(tmp_path, pump_revision())
    assert case.solved["verification_status"] == "VERIFIED"
    edc = public["pump"]
    t5, t5_edc = _points(case)["S5"].temperature, _points(edc)["S5"].temperature
    work, work_edc = case.run.state()["pump~W[work]"], edc.run.state()["pump~W[work]"]
    rel_t, rel_w = abs(t5 - t5_edc) / abs(t5_edc), abs(work - work_edc) / abs(work_edc)
    print(
        f"\nG6: T5 {t5!r} K (EDC-only {t5_edc!r}, rel {rel_t:.2e}); "
        f"W {work!r} W (EDC-only {work_edc!r}, rel {rel_w:.2e})"
    )
    assert rel_t <= 1e-12
    assert rel_w <= 1e-12


# -- X09: PR's liquid at the case's states ---------------------------------------------------


def test_vcm_a9_mixer_t4_and_valve_t10(public: dict[str, SimpleNamespace]) -> None:
    """VCM.A9: T4 (mixer of 3 and 16, outlet P the first inlet's) and T10 (valve 9 -> 10), each
    within 1e-8 relative; both differ from their inlet T (by 0.044 K and 0.452 K)."""
    mixed, throttled = _points(public["mixer"]), _points(public["valve"])
    t4, t10 = mixed["S4"].temperature, throttled["S10"].temperature
    rel4, rel10 = _rel(t4, STREAMS[4]["T_K"]), _rel(t10, STREAMS[10]["T_K"])
    print(
        f"\nVCM.A9: T4 {t4!r} K (ref {STREAMS[4]['T_K']}, rel {rel4:.2e}); "
        f"T10 {t10!r} K (ref {STREAMS[10]['T_K']}, rel {rel10:.2e})"
    )
    assert rel4 <= RELATIVE
    assert rel10 <= RELATIVE
    assert public["mixer"].run.state()["S4~P"] == float(STREAMS[4]["P_Pa"])
    assert t4 - float(STREAMS[3]["T_K"]) > 0.04
    assert t10 - float(STREAMS[9]["T_K"]) > 0.45


def test_vcm_a10_pump_t5_and_work(public: dict[str, SimpleNamespace]) -> None:
    """VCM.A10: `std.pump` (`isentropic`, η = 1) 4 -> 26 atm: T5 and the work within 1e-8
    relative (the work's bound is 1e-8 relative + τ_E; the test holds 1e-8 relative alone)."""
    case = public["pump"]
    t5 = _points(case)["S5"].temperature
    work = case.run.state()["pump~W[work]"]
    rel_t, rel_w = _rel(t5, STREAMS[5]["T_K"]), _rel(work, REF["duties_W"]["P-100_work"])
    print(
        f"\nVCM.A10: T5 {t5!r} K (ref {STREAMS[5]['T_K']}, rel {rel_t:.2e}); "
        f"W {work!r} W (ref {REF['duties_W']['P-100_work']}, rel {rel_w:.2e})"
    )
    assert rel_t <= RELATIVE
    assert rel_w <= RELATIVE


def _molar_masses() -> dict[str, float]:
    return {c: float(REF["inputs"]["registered"][c]["M"]) for c in IDS}


@pytest.mark.parametrize("stream", SINGLE_PHASE)
def test_vcm_a11_single_phase_streams(public: dict[str, SimpleNamespace], stream: int) -> None:
    """VCM.A11 at `stream`: its stream point opens one phase, labelled (`cubic.pr-v1` is a
    `single` model: FLUID), holding the whole amount, so β is exactly 0 or 1; which of the two is
    read from the enthalpy flow, n·ĥ within 1e-8 relative of the reference's n·h (a liquid and a
    vapour root differ by the latent heat; DECISION W3-WO5-4, finding W3-WO5-F2)."""
    connection = f"S{stream}"
    cases = [(name, c) for name, c in public.items() if connection in _points(c)]
    assert cases, connection
    row = STREAMS[stream]
    total = sum(float(v) for v in row["n_mol_s"].values())
    masses = _molar_masses()
    for name, case in cases:  # stream 4 is the mixer's outlet and the pump's feed
        point = _points(case)[connection]
        assert point.signature == ("FLUID",)
        ((label, amount),) = point.amounts
        assert label == "FLUID"
        assert amount == pytest.approx(total, rel=1e-12)
        state = case.run.state()
        present = [c for c in IDS if f"{connection}@{SUBSTREAM}~n[{c}]" in state]
        mass = sum(state[f"{connection}@{SUBSTREAM}~n[{c}]"] * masses[c] for c in present)
        enthalpy = state[f"{connection}~h"] * mass
        rel = _rel(enthalpy, str(Decimal(row["h_J_mol"]) * Decimal(row["n_tot_mol_s"])))
        print(
            f"\nVCM.A11 stream {stream} ({name}): {point.signature} holds {amount!r} of "
            f"{total!r} mol/s (beta ref {row['beta']}); n h {enthalpy!r} W (rel {rel:.2e}); "
            f"T {point.temperature!r} K"
        )
        assert rel <= RELATIVE


def test_vcm_a11_streams_8_and_10_are_built_and_the_rest_are_wo6s() -> None:
    """Streams 8 and 10 (14.3 K and 1.2 atm from a boundary) are among the checked streams;
    the 15 single-phase streams are the checked 11 and WO6's 4 (stream 13 is two-phase)."""
    assert {8, 10} <= set(SINGLE_PHASE)
    single = {s for s, row in STREAMS.items() if row["beta"] in ("0", "1")}
    assert single == set(SINGLE_PHASE) | set(WITH_WO6)
    assert len(single) == 15 and 13 not in single
