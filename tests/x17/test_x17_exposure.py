"""X17-WO4: the exposure of the transport items on the stream table (registration decision 4,
§8 E1-E3; ADR 0068 Amendment X17-A3, ADR 0019 Amendment 20).

E1's registered job is the two-phase water run TH-C1 (`s11-th`, IAPWS-95; X09's NH3 let-down is
not on this branch): its S4 is wet, so one stream lists a VAPOR and a LIQUID phase."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
from conftest import REPO_ROOT

from openflowsheet import resources
from openflowsheet.application import stream_table, stream_table_format, stream_transport
from openflowsheet.application.cli import main
from openflowsheet.canonical import document_sha256
from openflowsheet.methods.compose import route_items
from openflowsheet.methods.transport import coolprop, kinetic_gas
from openflowsheet.methods.transport.coolprop import CoolPropTransport
from openflowsheet.records.importers import legacy
from openflowsheet.registry import default_registry
from openflowsheet.schema_check import schema_errors

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import corpus_identity as f0  # noqa: E402

pytest.importorskip("CoolProp")

#: TH-C1's `transport=False` document as `main` gives it (d434c311, measured with this commit's
#: tree too): E2's byte identity.
TH_C1_TABLE_SHA256 = "c8a8bfac94debbade97b91721e9283943afffa951d2dbdf7765e3ef23417aa4f"
#: Two record files an installed package does not carry (review M1).
SYN: Final = "benchmarks/syn001/components.yaml"
S07: Final = "benchmarks/s07/components.yaml"


@pytest.fixture(scope="module")
def bundle(tmp_path_factory: pytest.TempPathFactory) -> Path:
    directory = tmp_path_factory.mktemp("x17-th-c1")
    with f0.pinned_threads():
        f0.solve("s11-th", "TH-C1", directory)
    return directory


def _files(directory: Path) -> dict[str, str]:
    return {
        str(p.relative_to(directory)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(directory.rglob("*"))
        if p.is_file()
    }


def _phases(document: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    return [
        (stream, phase)
        for stream in document["streams"]
        for phase in stream["substreams"][0]["phases"]
    ]


def _without_transport(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _without_transport(v) for k, v in value.items() if k != "transport"}
    if isinstance(value, list):
        return [_without_transport(v) for v in value]
    return value


def test_e1_each_cell_is_the_sources_evaluation_at_the_stored_state_bitwise(bundle: Path) -> None:
    """E1: every phase cell equals S-CP's evaluation at the stream's stored (T, P) and the phase's
    composition, bitwise; kinds and units as decision 2 (a); one-component, so `D_ms` is empty."""
    document = stream_table.from_bundle(bundle, transport=True)
    assert schema_errors("stream-table.schema.json", document) == []
    records = stream_transport.cells_for(
        "benchmarks/s05/components.yaml", "iapws95", ("H2O",), ("H2O",)
    ).records
    source = CoolPropTransport([("H2O", records["H2O"])])
    families = set()
    for stream, phase in _phases(document):
        family = phase["id"]["family"]
        families.add(family)
        expected = source.evaluate(
            family, np.array([stream["T"]]), np.array([stream["P"]]), np.array([phase["x"]])
        )
        cells = phase["transport"]
        for item, (kind, unit) in stream_transport.KINDS.items():
            if item == "D_ms":
                assert cells[item] == []
                continue
            served = expected[item]
            assert served.refusals == (None,), (stream["id"], family, item)
            want = {"value": float(served.values[0]), "unit": unit, "kind": kind}
            assert cells[item] == {**want, "source": coolprop.SOURCE_ID}
            assert cells[item]["value"].hex() == float(served.values[0]).hex()
    assert families == {"VAPOR", "LIQUID"}
    wet = [phase["id"]["family"] for stream, phase in _phases(document) if stream["id"] == "S4"]
    assert wet == ["VAPOR", "LIQUID"]


def test_e2_without_transport_the_document_is_mains_byte_for_byte(bundle: Path) -> None:
    """E2: `transport=False` (the default) gives main's document; `True` adds exactly the phase
    `transport` members and nothing else."""
    plain = stream_table.from_bundle(bundle)
    assert document_sha256(plain) == TH_C1_TABLE_SHA256
    assert document_sha256(stream_table.from_bundle(bundle, transport=False)) == (
        TH_C1_TABLE_SHA256
    )
    assert "transport" not in json.dumps(plain)
    with_cells = stream_table.from_bundle(bundle, transport=True)
    assert _without_transport(with_cells) == plain
    assert all("transport" in phase for _, phase in _phases(with_cells))
    text = stream_table_format.to_text(plain)
    assert "mu[" not in text and stream_table_format.to_csv(plain) == stream_table_format.to_csv(
        with_cells
    )


def test_e3_reading_transport_moves_no_state_certificate_or_bundle_byte(bundle: Path) -> None:
    """E3 (exposure side): the read is output only. The bundle's files are byte-identical after
    a `transport=True` read, the state hash and the VERIFIED certificate are the document's own,
    and every member but `transport` equals the plain read's (F0 is the acceptance's `--check`)."""
    before = _files(bundle)
    plain = stream_table.from_bundle(bundle)
    document = stream_table.from_bundle(bundle, transport=True)
    assert _files(bundle) == before
    assert document["verification_status"] == "VERIFIED"
    for member in ("state_sha256", "certificate_id", "verification_status", "energy", "basis"):
        assert document[member] == plain[member]


def test_the_routing_is_compose_route_items_with_the_stack_and_assignment() -> None:
    """DECISION X17-WO4-2: `routes()` is D3's routing of `SOURCES` with `ASSIGN`, as
    `compose.route_items` gives it for a split method (VAPOR, LIQUID)."""
    registry = default_registry()
    method = registry.resolve("property_method", "composed.pr-c1-v1")
    sources = [registry.resolve("property_source", s) for s in stream_transport.SOURCES]
    routed = route_items(method, sources, dict(stream_transport.ASSIGN))
    mine = stream_transport.routes()
    for item in stream_transport.ITEMS:
        for family in ("VAPOR", "LIQUID"):
            key = f"{item}@{family}"
            assert mine[key] == (routed[key] if isinstance(routed[key], str) else None), key
    assert mine["mu@VAPOR"] == mine["lambda@LIQUID"] == coolprop.SOURCE_ID
    assert mine["D_ms@VAPOR"] == mine["D_ms@FLUID"] == kinetic_gas.SOURCE_ID
    assert mine["D_ms@LIQUID"] is None and mine["mu@SOLID"] is None


def test_an_unserved_item_and_a_mixture_are_typed_cells() -> None:
    """Decision 2 (f): an (item, family) no source serves is `property_not_provided(<provider>,
    <item>@<FAMILY>)` per pair; a two-component LIQUID is S-CP's `transport_mixture_unsupported`;
    a two-component VAPOR's Đ is S-KG's value, one cell per declared pair."""
    cells = stream_transport.cells_for(
        "benchmarks/l01/components.yaml", "pr", ("N2", "O2"), ("O2", "N2")
    )
    liquid = cells.object("LIQUID", (90.0, 101325.0), (0.5, 0.5))
    assert liquid["D_ms"] == [
        {
            "pair": ["O2", "N2"],
            "refused": "property_not_provided",
            "params": {"provider": "pr", "property": "D_ms@LIQUID"},
        }
    ]
    assert liquid["mu"]["refused"] == "transport_mixture_unsupported"
    vapor = cells.object("VAPOR", (300.0, 101325.0), (0.79, 0.21))
    ((pair),) = vapor["D_ms"]
    assert pair["pair"] == ["O2", "N2"] and pair["source"] == kinetic_gas.SOURCE_ID
    assert pair["kind"] == "diffusivity" and pair["unit"] == "m2/s" and pair["value"] > 0.0


def test_the_cli_flag_and_the_text_rows(bundle: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`streams --transport` (bundle directory): the JSON carries the objects, the text one row per
    item and family; without the flag the output is the plain table's."""
    assert main(["streams", str(bundle), "--format", "json", "--transport"]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed == stream_table.from_bundle(bundle, transport=True)
    assert main(["streams", str(bundle), "--format", "text", "--transport"]) == 0
    text = capsys.readouterr().out
    assert "mu[VAPOR] [Pa s]" in text and "lambda[LIQUID] [W/(m K)]" in text
    assert main(["streams", str(bundle), "--format", "text"]) == 0
    assert capsys.readouterr().out == stream_table_format.to_text(stream_table.from_bundle(bundle))


def test_a_missing_coolprop_refuses_its_cells(monkeypatch: pytest.MonkeyPatch) -> None:
    """DECISION X17-WO4-4: a source that cannot be built here refuses each of its cells."""

    def absent(self: Any, components: Any) -> None:
        raise ImportError("CoolProp")

    monkeypatch.setattr(coolprop.CoolPropTransport, "__init__", absent)
    cells = stream_transport.cells_for(
        "benchmarks/s05/components.yaml", "iapws95", ("H2O",), ("H2O",)
    )
    found = cells.object("LIQUID", (300.0, 101325.0), (1.0,))
    refusal = {
        "refused": "dependency_missing",
        "params": {"id": coolprop.SOURCE_ID, "extra": "coolprop"},
    }
    assert found == {"mu": refusal, "lambda": copy.deepcopy(refusal), "D_ms": []}


def test_a_record_file_an_installed_package_lacks_refuses_its_cells(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review M1, DECISION X17-FIX-1: outside a checkout the SYN-001 and CoolProp-HEOS (s07)
    record files are not available (not in `resources.PACKAGED`); every cell a source would serve
    is `data_unavailable(<sha>)`, the committed index's SHA of the first component's record (the
    record the importer gives in a checkout), and the table is a valid, hashable document."""
    with f0.pinned_threads():
        f0.solve("g8", "SYN-001-all-vapor-420K", tmp_path)
    expected = {}
    for source in (SYN, S07):
        assert source not in resources.PACKAGED
        profile = next(p for p in legacy.profiles() if p.file == source)
        data = legacy.available_bytes(source)
        assert data is not None
        outcomes = reversed(legacy.import_file(profile, data).records)
        expected[source] = {
            o.record["id"]: o.record_sha256
            for o in outcomes
            if o.record["record_type"] == "component"
        }
    monkeypatch.setattr(legacy, "_checkout_root", lambda: None)
    refusal = {"refused": "data_unavailable", "params": {"sha": expected[SYN]["A"]}}
    document = stream_table.from_bundle(tmp_path, transport=True)
    assert schema_errors("stream-table.schema.json", document) == []
    assert len(document_sha256(document)) == 64
    families = set()
    for _, phase in _phases(document):
        families.add(family := phase["id"]["family"])
        cells = phase["transport"]
        assert cells["mu"] == cells["lambda"] == refusal
        assert cells["D_ms"]
        for pair in cells["D_ms"]:
            if family in kinetic_gas.PHASES:
                assert pair == {"pair": pair["pair"], **refusal}
            else:
                assert pair["refused"] == "property_not_provided"
    assert "VAPOR" in families
    heos = stream_transport.cells_for(S07, "coolprop-heos", ("N2", "H2O"), ("H2O", "N2"))
    s07 = {"refused": "data_unavailable", "params": {"sha": expected[S07]["N2"]}}
    vapor = heos.object("VAPOR", (400.0, 101325.0), (0.5, 0.5))
    assert vapor == {"mu": s07, "lambda": s07, "D_ms": [{"pair": ["H2O", "N2"], **s07}]}
