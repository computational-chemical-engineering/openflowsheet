"""The stream table of `std.*` runs (ADR 0068, the amendment on v2 runs; `stream_table_v2`)."""

# ruff: noqa: E402

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

for _name in ("f5", "f6", "w3"):
    sys.path.insert(0, str(Path(__file__).parent / _name))

import test_energy_connections as energy
import test_modes_refused as fb04
import test_std_decanter as decanter
import test_template_run as template
import test_w3_signals as signals
from jsonschema import Draft202012Validator
from test_energy_connections import sheet_route  # noqa: F401  (a fixture)
from test_std_decanter import decanter_route  # noqa: F401  (a fixture)

from openflowsheet.application import stream_table, stream_table_format
from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.revision_run import run_v2_compiled_session
from openflowsheet.application.stream_table_v2 import build
from openflowsheet.canonical import canonical_json
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.registry import default_registry
from openflowsheet.run import replay_v2
from openflowsheet.run.bundle_v2 import read_manifest
from openflowsheet.verify.verdict import CheckPolicy

#: FB-04's S2: T of IAPWS-95 at its (h, P), 50 digits (`docs/derivations`, the FB-04 reference).
S2_REFERENCE = 364.90799888540881


_SCHEMA = json.loads(
    (Path(__file__).parents[1] / "schemas" / "stream-table.schema.json").read_text("utf-8")
)


def _validate(document: dict[str, Any]) -> None:
    Draft202012Validator(_SCHEMA).validate(document)


def _bundle(document: dict[str, Any], store: Any, directory: Path) -> Any:
    runs: list[Any] = []
    run_v2_compiled_session(
        document,
        directory,
        run_id="st-v2",
        store=store,
        policy=F6_COMPILED_V1,
        check_policy=CheckPolicy(),
        policy_requested=F6_COMPILED_V1.policy_id,
        on_run=runs.append,
    )
    return runs[0]


@pytest.fixture(scope="module")
def cases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, tuple[Path, Any, Any]]:
    """Each plant's bundle on disk, its store and its live run."""
    root = tmp_path_factory.mktemp("stv2")
    library = template.Library()
    plants = {
        "fb04": (fb04.FB04, fb04.stack()),
        "pid": (signals._pid_loop(), signals.stack()),
        "template": (template.plant(library), template._stack(library)),
    }
    return {
        name: (root / name, store, _bundle(document, store, root / name))
        for name, (document, store) in plants.items()
    }


def _agrees(document: dict[str, Any], run: Any) -> int:
    """`document` against the certificate's own stream states: T bitwise, phase sets equal."""
    _validate(document)
    points = {p.connection: p for p in run.certified.stream_points}
    compared = 0
    for stream in document["streams"]:
        point = points.get(stream["id"])
        if point is None:
            assert stream["dormant"], stream["id"]
            assert stream["T"] is None
            assert stream["absent"]["T"]["code"] == "zero_flow"
            continue
        compared += 1
        assert stream["T"].hex() == point.temperature.hex()
        (substream,) = stream["substreams"]
        amounts = {family: n for family, n in point.amounts if n != 0.0}
        found: dict[str, float] = {}
        for phase in substream["phases"]:
            family = phase["id"]["family"]
            found[family] = found.get(family, 0.0) + phase["n_total"]
        assert found == pytest.approx(amounts, rel=1e-15)
        assert len(substream["phases"]) == len(point.signature)
        held = sum(p["H_flow"] for p in substream["phases"])
        assert held == pytest.approx(substream["H_flow"], rel=1e-6, abs=1.0)
    return compared


@pytest.mark.parametrize("name", ["fb04", "pid", "template"])
def test_the_table_of_a_bundle_on_disk_is_the_certificate_s(
    cases: dict[str, tuple[Path, Any, Any]], name: str
) -> None:
    directory, store, run = cases[name]
    document = stream_table.from_bundle(directory, store=store)
    assert _agrees(document, run) == len(document["streams"]) >= 2
    assert document["verification_status"] == "VERIFIED"
    assert document["evaluator"]["phase_rule"] == "st-phase-rule-v2"
    again = stream_table.from_bundle(directory, store=store)
    assert canonical_json(again) == canonical_json(document)
    print("\n" + stream_table_format.to_text(document))
    csv = stream_table_format.to_csv(document)
    assert len(csv.splitlines()) > len(document["streams"])


def test_fb04_s_outlet_is_the_50_digit_state(cases: dict[str, tuple[Path, Any, Any]]) -> None:
    directory, store, _ = cases["fb04"]
    document = stream_table.from_bundle(directory, store=store)
    wet = [s for s in document["streams"] if len(s["substreams"][0]["phases"]) == 2]
    (outlet,) = wet
    assert abs(outlet["T"] - S2_REFERENCE) <= 1e-9
    (substream,) = outlet["substreams"]
    vapour = substream["phases"][0]
    assert vapour["id"]["family"] == "VAPOR"
    assert substream["vapor_fraction_molar"] == vapour["phase_fraction_molar"]
    for unit in document["energy"]["units"]:
        (row,) = [c for c in unit["checks"] if c["id"].startswith("energy_balance.")]
        assert abs(unit["closure"]) <= row["tolerance"]


def test_the_signals_show(
    cases: dict[str, tuple[Path, Any, Any]],
) -> None:
    directory, store, run = cases["pid"]
    document = stream_table.from_bundle(directory, store=store)
    state = run.state()
    assert document["signals"]
    for signal in document["signals"]:
        assert signal["value"] == state[f"{signal['id']}~s"]
        assert signal["quantity_kind"]
    assert "signals (SI):" in stream_table_format.to_text(document)


def _built(run_of: Any) -> tuple[dict[str, Any], Any]:
    """The table below the public route: `run_of()`'s run, whose material the tests patch in, so
    that no bundle of it can be read back."""
    seen: list[Any] = []
    original = route.compile_v2

    def compiled(*args: Any) -> Any:
        seen.append(args)
        return original(*args)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(route, "compile_v2", compiled)
        run = run_of()
    state, certificate = (
        json.loads(canonical_json(run.artifacts[f"solution-{name}.json"]))
        for name in ("state", "certificate")
    )
    manifest = {"outcome": run.result.outcome, "run_id": "below"}
    source: dict[str, str | None] = {}
    document = build(original(*seen[0]), state, certificate, manifest, CheckPolicy(), source)
    return document, run


def test_an_energy_connection_shows(sheet_route: dict[str, Any]) -> None:  # noqa: F811
    """HD-a's two heaters joined by a heat connection (its material is patched in)."""
    document, run = _built(lambda: energy._run(energy._hd_a()))
    _agrees(document, run)
    (connection,) = document["energy"]["connections"]
    value = connection["value"]
    assert value == run.state()[f"{connection['id']}~Q"] != 0.0
    duties = {u["id"]: u["Q"] for u in document["energy"]["units"]}
    ends = [connection[end]["instance"] for end in ("from", "to")]
    assert [duties[end] for end in ends] == [-value, value]
    text = stream_table_format.to_text(document)
    assert "energy connections [W]:" in text
    print("\n" + text)


@pytest.mark.parametrize("pattern", ["one_liquid", "vapor_dormant", "three_phases"])
def test_a_decanter_below_the_public_route(decanter_route: None, pattern: str) -> None:  # noqa: F811
    run_of = {
        "one_liquid": decanter._one_liquid,
        "vapor_dormant": decanter._vapor_dormant,
        "three_phases": lambda: decanter._run(decanter.decanter_revision()),
    }[pattern]
    document, run = _built(run_of)
    compared = _agrees(document, run)
    dormant = [s["id"] for s in document["streams"] if s["dormant"]]
    assert compared + len(dormant) == len(document["streams"])
    assert bool(dormant) == (pattern != "three_phases")
    by_id = {s["id"]: s["substreams"][0] for s in document["streams"]}
    drum = {u.instance: u for u in run.evidence.units}["decanter"]
    state = run.state()
    for name in drum.outlets:
        if name in dormant:
            continue
        slots = next(s for s in run.evidence.streams if s.connection == name)
        amounts = [state[a] for a in slots.amounts]
        assert by_id[name]["x"] == [a / sum(amounts) for a in amounts]
    print(
        "\n", pattern, {k: (v["vapor_fraction_molar"], v["phase_source"]) for k, v in by_id.items()}
    )
    if pattern == "three_phases":
        # a gas on a `single` method is all vapour; the drum's liquids are none
        fractions = sorted(by_id[name]["vapor_fraction_molar"] for name in drum.outlets)
        assert fractions == [0.0, 0.0, 1.0]
        (feed,) = drum.inlets
        gas = next(n for n in drum.outlets if by_id[n]["vapor_fraction_molar"] == 1.0)
        assert by_id[feed]["n_total"] > by_id[gas]["n_total"] > 0.0


def _sealed(directory: Path, manifest: dict[str, Any]) -> None:
    """The edited `manifest` written with its own self-hash, so that the edit is all that a
    reader can object to."""
    path = directory / "run-manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest["manifest_sha256"] = read_manifest(directory)[0].manifest_sha256
    path.write_text(json.dumps(manifest), encoding="utf-8")


def _resealed(directory: Path, name: str, document: Any) -> None:
    """`document` written as the artifact `name`, the manifest's index moved with it."""
    data = canonical_json(document)
    (directory / "artifacts" / name).write_bytes(data)
    path = directory / "run-manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["artifacts"][name] = hashlib.sha256(data).hexdigest()
    _sealed(directory, manifest)


def _copied(cases: dict[str, tuple[Path, Any, Any]], to: Path) -> Path:
    import shutil

    return Path(shutil.copytree(cases["fb04"][0], to / "run"))


def _refused(directory: Path, store: Any) -> stream_table.StreamTableError:
    with pytest.raises(stream_table.StreamTableError) as caught:
        stream_table.from_bundle(directory, store=store)
    print("\n", caught.value.code, caught.value.message)
    return caught.value


def test_a_changed_record_is_refused(
    cases: dict[str, tuple[Path, Any, Any]], tmp_path: Path
) -> None:
    directory = _copied(cases, tmp_path)
    record = next((directory / "artifacts" / "records").iterdir())
    record.write_bytes(record.read_bytes().replace(b"1", b"2", 1))
    error = _refused(directory, cases["fb04"][1])
    assert (error.code, bool(error.detail["tampered"])) == ("unsupported", True)


@pytest.mark.parametrize("change", ["unavailable", "changed"])
def test_a_method_that_is_not_the_bundle_s_is_refused(
    cases: dict[str, tuple[Path, Any, Any]], monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    snapshot = json.loads(json.dumps(default_registry().snapshot()))
    directory, store, run = cases["fb04"]
    default = run.evidence.property_methods["default"]
    method = next(r for r in snapshot["extensions"] if r["id"] == default)
    if change == "changed":
        method["self_sha256"] = "0" * 64
    else:
        snapshot["extensions"].remove(method)

    class Registry:
        def snapshot(self) -> dict[str, Any]:
            return dict(snapshot)

    monkeypatch.setattr(replay_v2, "default_registry", Registry)
    error = _refused(directory, store)
    assert error.code == "unsupported"
    assert error.message.startswith(f"extension_{change}(property_method, {method['id']}")


def test_an_altered_phase_set_gives_no_number(
    cases: dict[str, tuple[Path, Any, Any]], tmp_path: Path
) -> None:
    directory, store = _copied(cases, tmp_path), cases["fb04"][1]
    path = directory / "artifacts" / "solution-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    entry = next(e for e in state["state_points"] if e["signature"] == "VAPOR+LIQUID")
    entry["signature"] = "VAPOR"
    path.write_bytes(canonical_json(state))
    assert _refused(directory, store).code == "unsupported"  # the bytes are not the manifest's
    _resealed(directory, "solution-state.json", state)
    document = stream_table.from_bundle(directory, store=store)
    _validate(document)
    producer = entry["point"].split("#")[0]
    hit = [s for s in document["streams"] if s["from"] == producer]
    assert hit
    for stream in hit:
        assert stream["T"] is None
        assert stream["absent"]["T"]["params"]["status"] == "phase_set_differs"
        assert stream["substreams"][0]["phases"] == []
        assert stream["substreams"][0]["vapor_fraction_molar"] is None


def test_a_run_that_is_not_verified_says_so(
    cases: dict[str, tuple[Path, Any, Any]], tmp_path: Path
) -> None:
    directory, store = _copied(cases, tmp_path), cases["fb04"][1]
    path = directory / "artifacts" / "solution-certificate.json"
    certificate = json.loads(path.read_text(encoding="utf-8"))
    certificate["verification_status"] = "UNVERIFIED"
    _resealed(directory, "solution-certificate.json", certificate)
    document = stream_table.from_bundle(directory, store=store)
    assert document["verification_status"] == "UNVERIFIED"
    assert stream_table_format.to_text(document).startswith("WARNING: verification_status")


def test_another_bundle_format_is_d5_s_refusal(tmp_path: Path) -> None:
    (tmp_path / "run-manifest.json").write_text('{"bundle_format": "x-v9"}', encoding="utf-8")
    error = _refused(tmp_path, None)
    assert (error.code, error.message) == ("unsupported", "bundle_format_unsupported(x-v9)")
