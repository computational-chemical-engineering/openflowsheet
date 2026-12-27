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

from openflowsheet import __version__, resources
from openflowsheet.application import stream_table, stream_table_format, stream_transport
from openflowsheet.application.cli import main
from openflowsheet.canonical import document_sha256
from openflowsheet.methods.transport import coolprop, kinetic_gas
from openflowsheet.methods.transport.coolprop import CoolPropTransport
from openflowsheet.methods.transport.kinetic_gas import KineticGas
from openflowsheet.models.revision_flowsheet import lowered_document, parse_revision
from openflowsheet.records.importers import legacy
from openflowsheet.schema_check import schema_errors

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import corpus_identity as f0  # noqa: E402

pytest.importorskip("CoolProp")

#: TH-C1's `transport=False` document as `main` gives it (d434c311, measured with this commit's
#: tree too): E2's byte identity.
TH_C1_TABLE_SHA256 = "c8a8bfac94debbade97b91721e9283943afffa951d2dbdf7765e3ef23417aa4f"
#: The package version the pin above was taken at: build provenance, held equal (R-1135, RP 7.3).
TH_C1_TABLE_VERSION: Final = "0.7.0.dev0"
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


@pytest.fixture(scope="module")
def vapour_bundle(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    """Review S2: a converged multi-component vapour inside S-KG's domain. M02's registered C1
    flash (`m01` records, `pr-c1`) at 10 bar, the flash at 240 K, its component set declared
    CH4, NH3, H2, Ar, N2 against the provider's H2, N2, NH3, Ar, CH4: five components, ten pairs,
    pairs that reverse between the two orders."""
    revision = f0.revision_document("m02", "C1-FLASH-F1-M02-v1")
    revision["component_set"]["components"] = ["CH4", "NH3", "H2", "Ar", "N2"]
    for spec in revision["specifications"]:
        if spec["kind"] == "pressure":
            spec["value"] = 1.0e6
        elif spec["kind"] == "temperature" and spec["target"]["object_id"] != "S1":
            spec["value"] = 240.0
    directory = tmp_path_factory.mktemp("x17-m02-vapour")
    with f0.pinned_threads():
        f0.solve("m02", "C1-FLASH-F1-M02-v1", directory, revision)
    return directory, revision


def _expected(item: str, source: str, served: Any, column: int | None) -> dict[str, Any]:
    """The cell `served` (one state) gives: its refusal, or its value (`column` of Đ)."""
    (refusal,) = served.refusals
    if refusal is not None:
        return {"refused": refusal.code, "params": dict(refusal.params)}
    kind, unit = stream_transport.KINDS[item]
    value = served.values[0] if column is None else served.values[0, column]
    return {"value": float(value), "unit": unit, "kind": kind, "source": source}


def test_e1_a_multicomponent_vapour_is_the_cores_evaluation_bitwise(
    vapour_bundle: tuple[Path, dict[str, Any]],
) -> None:
    """Review S2: every cell of every phase of a five-component bundle equals its routed source's
    evaluation at the stored state (T, P, the phase's amounts in provider order), bitwise; each Đ
    cell is S-KG's column of its pair (`KineticGas.pairs`, provider order), whichever order the
    pair is declared in."""
    bundle, revision = vapour_bundle
    document = stream_table.from_bundle(bundle, transport=True)
    assert document["verification_status"] == "VERIFIED"
    assert schema_errors("stream-table.schema.json", document) == []
    provider = parse_revision({**lowered_document(revision), "specifications": []}).components
    declared = tuple(c["id"] for c in document["components"])
    assert declared != provider and sorted(declared) == sorted(provider)
    record_source = revision["component_set"]["record_source"]
    cells = stream_transport.cells_for(record_source, "pr-c1-v1", provider, declared)
    pairs = [(ident, cells.records[ident]) for ident in provider]
    sources: dict[str, CoolPropTransport | KineticGas] = {
        coolprop.SOURCE_ID: CoolPropTransport(pairs),
        kinetic_gas.SOURCE_ID: KineticGas(
            kinetic_gas.parameters_from_records(pairs, cells.parameter_sets)
        ),
    }
    valued = []
    for stream, phase in _phases(document):
        family = phase["id"]["family"]
        amounts = dict(zip(declared, phase["n"], strict=True))
        n = [amounts[ident] for ident in provider]
        total = sum(n)
        y = np.array([[value / total for value in n]])
        routed = stream_transport.routes(int(np.count_nonzero(y)))
        # S1, S2: five-component vapours (S-KG); S3: the flash liquid, NH3 alone (S-CP)
        scp_or_skg = coolprop.SOURCE_ID if family == "LIQUID" else kinetic_gas.SOURCE_ID
        assert routed[f"mu@{family}"] == routed[f"lambda@{family}"] == scp_or_skg
        t, p = np.array([stream["T"]]), np.array([stream["P"]])
        found = {name: source.evaluate(family, t, p, y) for name, source in sources.items()}
        got = phase["transport"]
        for item in ("mu", "lambda"):
            source = routed[f"{item}@{family}"]
            assert source is not None
            assert got[item] == _expected(item, source, found[source][item], None), item
        source = routed[f"D_ms@{family}"]
        if source is None:
            unserved = {"provider": "pr-c1-v1", "property": f"D_ms@{family}"}
            assert {cell["refused"] for cell in got["D_ms"]} == {"property_not_provided"}
            assert all(cell["params"] == unserved for cell in got["D_ms"])
            continue
        kg = sources[source]
        assert isinstance(kg, KineticGas)
        listed = [(a, b) for k, a in enumerate(declared) for b in declared[k + 1 :]]
        assert [cell["pair"] for cell in got["D_ms"]] == [list(pair) for pair in listed]
        for cell, (a, b) in zip(got["D_ms"], listed, strict=True):
            column = kg.pairs.index(tuple(sorted((provider.index(a), provider.index(b)))))
            want = _expected("D_ms", source, found[source]["D_ms"], column)
            assert cell == {"pair": [a, b], **want}, (stream["id"], a, b)
            assert cell["value"].hex() == want["value"].hex()
            valued.append((stream["id"], a, b))
    assert len(valued) == 20  # S1 (feed, 673.15 K) and S2 (flash vapour, 240 K), ten pairs each
    served = [
        (phase["transport"][i]["source"], phase["id"]["family"])
        for _, phase in _phases(document)
        for i in ("mu", "lambda")
    ]
    assert served == [(kinetic_gas.SOURCE_ID, "VAPOR")] * 4 + [(coolprop.SOURCE_ID, "LIQUID")] * 2


def _at_pin_version(table: dict[str, Any]) -> dict[str, Any]:
    """The table with its one version member, checked to be the live one, at the pin's (R-1135)."""
    assert table["evaluator"]["package_version"] == __version__
    return {**table, "evaluator": {**table["evaluator"], "package_version": TH_C1_TABLE_VERSION}}


@pytest.mark.bitwise_baseline(row="X07a-L14")
def test_e2_without_transport_the_document_is_mains_byte_for_byte(bundle: Path) -> None:
    """E2: `transport=False` (the default) gives main's document, whose digest is of Linux's bits.
    The test below is its companion on every platform."""
    plain = stream_table.from_bundle(bundle)
    assert document_sha256(_at_pin_version(plain)) == TH_C1_TABLE_SHA256
    untransported = stream_table.from_bundle(bundle, transport=False)
    assert document_sha256(_at_pin_version(untransported)) == TH_C1_TABLE_SHA256


def test_e2_transport_adds_its_members_and_nothing_else(bundle: Path) -> None:
    """E2: `False` is the default and has no transport; `True` adds exactly the phase `transport`
    members."""
    plain = stream_table.from_bundle(bundle)
    assert stream_table.from_bundle(bundle, transport=False) == plain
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


def test_the_routing_is_the_tables_default_of_adr_0068_x17_a3() -> None:
    """Card `ofs-line07-x17-routing` A (ADR 0068 X17-A3): μ and λ of a one-component phase to
    S-CP, of any other VAPOR or FLUID phase to S-KG; Đ to S-KG; a LIQUID mixture stays with S-CP
    (DECISION X17-FIX-6); SOLID and Đ of a LIQUID are served by no source."""
    scp, skg = coolprop.SOURCE_ID, kinetic_gas.SOURCE_ID
    pure, mixture = stream_transport.routes(1), stream_transport.routes(3)
    for item in ("mu", "lambda"):
        for family in ("VAPOR", "LIQUID", "FLUID"):
            assert pure[f"{item}@{family}"] == scp, (item, family)
        assert mixture[f"{item}@VAPOR"] == mixture[f"{item}@FLUID"] == skg
        assert mixture[f"{item}@LIQUID"] == scp
        assert pure[f"{item}@SOLID"] is None and mixture[f"{item}@SOLID"] is None
    for routed in (pure, mixture):
        assert routed["D_ms@VAPOR"] == routed["D_ms@FLUID"] == skg
        assert routed["D_ms@LIQUID"] is None and routed["D_ms@SOLID"] is None


def test_a_pure_and_a_mixed_vapour_name_their_sources_with_no_fallback() -> None:
    """Card A, cell by cell: a pure N2 vapour is S-CP's, an N2-O2 vapour S-KG's (μ, λ and Đ), and
    a pure fluid CoolProp does not know (N2's record with no CAS match, S-KG's parameters still
    matched by InChIKey) is S-CP's `transport_component_unsupported`, never S-KG's number."""
    cells = stream_transport.cells_for(
        "benchmarks/l01/components.yaml", "pr", ("N2", "O2"), ("O2", "N2")
    )
    state = (300.0, 101325.0)
    pure = cells.object("VAPOR", state, (1.0, 0.0))
    assert pure["mu"]["source"] == pure["lambda"]["source"] == coolprop.SOURCE_ID
    assert pure["mu"]["value"] > 0.0 and pure["lambda"]["value"] > 0.0
    mixed = cells.object("VAPOR", state, (0.79, 0.21))
    for item in ("mu", "lambda"):
        assert mixed[item]["source"] == kinetic_gas.SOURCE_ID and mixed[item]["value"] > 0.0
    ((pair),) = mixed["D_ms"]
    assert pair["source"] == kinetic_gas.SOURCE_ID
    unknown = copy.deepcopy(dict(cells.records["N2"]))
    unknown["identifiers"]["cas"] = "0000-00-0"
    nameless = stream_transport.TransportCells(
        "pr", ("X", "O2"), ("X", "O2"), {**cells.records, "X": unknown}, cells.parameter_sets
    )
    alone = nameless.object("VAPOR", state, (1.0, 0.0))
    for item in ("mu", "lambda"):
        assert alone[item] == {
            "refused": "transport_component_unsupported",
            "params": {"source": coolprop.SOURCE_ID, "component": "X"},
        }
    with_o2 = nameless.object("VAPOR", state, (0.79, 0.21))
    assert with_o2["mu"] == {**mixed["mu"]} and with_o2["lambda"] == {**mixed["lambda"]}
    assert with_o2["D_ms"] == [{**pair, "pair": ["X", "O2"]}]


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
