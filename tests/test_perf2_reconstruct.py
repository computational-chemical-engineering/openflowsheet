"""LINE07 PERF-2b: the strict identity judge, the reconstruction proof and without_PERF2.

- The strict judge (`benchmarks/perf/run.py --identity`) passes on the P0 sets and fails on them
  plus count-run3 on exactly the 17 (fixture, kind) pairs of PERF-2's raw drift; it fails on a
  missing pair, a structural-only difference, a wrong digest presence and a status difference.
- The leaf classifier registers only PERF-2-RES's moves and refuses anything else.
- The next protocol's benchmark-side `certificate_canonical_sha256` (PERF-2d, codex PERF-2b-RES (a))
  equals the bundle's certificate bytes on F1 (cold, replay) and, from PERF-2e-1, on the legacy
  route (F4 cold), beside the unchanged sample digest; a sample whose two disagree fails the
  strict judge. Under PERF-2e-2's presence rules (new samples, by protocol digest) a missing field,
  a missing bundle digest, a bundle digest on F5D and an altered field each fail it.
- without_PERF2: the head registry with only `cubic.pr-v1`'s `self_sha256` restored reproduces the
  prior pin 1b705c14 and P0's snapshot bytes.
- The reconstruction (`benchmarks/perf/reconstruct.py`) reproduces every affected row's exact P0
  certificate and structural digest, and each of the six negative controls (PERF-2-RES 1's five and
  PERF-2b-RES's `missing_bundle`) makes it fail. A missing or an extra preimage or bundle on
  either side is a failure (`check_pack`, against `required_sets`: 22 and 21). These
  need the preimage pack (`--prepare`, workstation evidence under `evidence/**/artifacts/`, not
  committed; its archive and digest: DECISION PERF-2d-2): they are skipped where it is absent, with
  the reason "pack absent: proof not reproduced here", and `--check` without it exits non-zero.
- The archive is committed (PERF-2e, codex PERF-2d-RES) with its pinned sha256; `--extract` into a
  fresh directory reproduces the committed listing and refuses unpinned bytes, a member outside
  `pack/` (absolute, `..`) and a link.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from m04_schema_fixtures import machine_class  # noqa: E402

from benchmarks.perf import reconstruct, run  # noqa: E402
from benchmarks.perf.run import identity_across  # noqa: E402

PROTOCOL: Final = json.loads((ROOT / "benchmarks/perf/protocol.json").read_text("utf-8"))
#: PERF-2's raw drift (PERF-2-RES: 22 certificate and 20 structural sample differences), by pair.
DRIFT: Final = (
    "F1:c1,F1:c2,F1:cold,F1:replay,F1:warm,F5:c1,F5:c2,F5:cold,F5:warm,F5D:cold,S1-U100:cold,"
    "S1-U10:cold,S1-U20:cold,S1-U40:cold,S1-U70:cold,X2:cold,X2:warm"
)
#: Re-taken on wp/X10G (WO3, ruling S1-R2 (a)): `methods.json` gained `max_components` on the two
#: helmholtz methods (ADR 0065 Amendment 8), so every registry digest that contains it moved
#: (1b705c14 -> 1134d5d6; with STAB1's trial set c3fd6c6f -> 47375d80).
#: wp/X17's own re-takes from 1b705c14 (c3fd6c6f with STAB1's trial set): WO1, ruling
#: LINE07-X17-WO1-R3 (`methods/vocabulary.py`'s `VERSION` `vocab-v2` written into the five
#: `methods.json` descriptors) -> f77abad1 (c62bbb66); WO3, X17-WO3-10 (`methods/compose.py` in the
#: four composed methods' implementation sets) -> 4b11c9b9 (3fda2e5b); WO5, X17-WO5-2
#: (`resources.py` in those sets, `PACKAGED` gains the `x17-transport-v1` record) -> a95574e5
#: (f884e42b). Re-taken at the merge of main 2d019182 into wp/X17 (X17-MM): both parents' moves
#: together, 1134d5d6 (main) / a95574e5 (wp/X17) -> 817b5dd0 (47375d80 / f884e42b -> a8336435).
PRIOR_REGISTRY_PIN: Final = "817b5dd0459fe217f2c39d563bbe3784a2c8d87e4802ad0e47e5b5bfd21e6d0e"
#: The descriptor STAB1 added after PERF-2, and the head's registry without PERF-2's change but
#: with it (wp/STAB1 close-out).
STAB1_TRIAL_SET: Final = ("stability_trial_set", "F5-trials-v2", "1.0.0")
WITH_STAB1_REGISTRY_PIN: Final = "a83364357cf9600fdeba600d5a0be10c6b98dcb32929728f60e4096cb01b295b"
#: The kinds F7-WO1 registered after PERF-2 (ADR 0066 D3, `units.json`), left out as W3's units are.
F7_HOLDUP_KINDS: Final = frozenset(
    ("holdup_kind", name, "1.0.0")
    for name in ("amount", "angular_momentum", "attribute", "internal_energy", "wall_energy")
)
#: The run kinds and solver routes F7-WO7a registered after PERF-2 (ADR 0066 D10, `runs.json`).
F7_RUN_DESCRIPTORS: Final = frozenset(
    ("run_kind", name, "1.0.0")
    for name in (
        "simulation",
        "optimization",
        "transient",
        "synthesis",
        "batch",
        "analysis",
        "study",
        "acquisition",
    )
) | frozenset(
    ("solver_route", name, "1.0.0")
    for name in (
        "steady-eo",
        "steady-legacy",
        "steady-coupled",
        "steady-compiled",
        "nlp-ipopt",
        "dae-bdf",
        "loa",
        "pinch",
    )
)
#: The unit W3-WO2b registered after PERF-2 (ADR 0065 Amendment 9-7, `std.json`), left out with
#: STAB1's trial set: the pins above stay the registries without it.
W3_REACTOR: Final = ("unit_model", "std.conversion_reactor", "1.0.0")
#: The unit W3-WO3b registered after PERF-2 (Amendment 9-7), left out as the reactor is.
W3_SEPARATOR: Final = ("unit_model", "std.component_separator", "1.0.0")
#: F6-WO7b1 registered `std.pid` and the coordinate `controller_regime` after PERF-2 (ADR 0065
#: D10): left out as W3's units are.
F6_WO7B_REGISTERED: Final = frozenset(
    {("unit_model", "std.pid", "1.0.0"), ("discrete_coordinate", "controller_regime", "1.0.0")}
)
W3_UNITS: Final = frozenset({W3_REACTOR, W3_SEPARATOR}) | F6_WO7B_REGISTERED
#: The reactors and the kinetics kind X13-UNITS registered after PERF-2 (ADR 0082), left out
#: likewise.
X13_UNITS: Final = frozenset(
    {
        ("unit_model", "std.gibbs_reactor", "1.0.0"),
        ("unit_model", "std.equilibrium_reactor", "1.0.0"),
        ("unit_model", "std.cstr", "1.0.0"),
        ("unit_model", "std.pfr", "1.0.0"),
        ("kinetics_kind", "power_law", "1.0.0"),
    }
)
#: The dynamic units TX-WO4 registered after PERF-2 (F7-refresh 3.7), left out likewise.
TX_UNITS: Final = frozenset(
    {("unit_model", "std.flash.dynamic", "1.0.0"), ("unit_model", "std.pid.dynamic", "1.0.0")}
)
#: The `property_source`s X17-WO2 and X17-WO3 registered after PERF-2 (S-KG, S-CP; left out
#: with STAB1's trial set and W3's units, so the pins above do not move for them).
X17_SOURCES: Final = frozenset(
    {
        ("property_source", "transport.kinetic-gas-v1", "1.0.0"),
        ("property_source", "transport.coolprop-v1", "1.0.0"),
    }
)
#: The data source whose implementation module E0 changed after PERF-2 (DECISION E0-3:
#: `records/importers/legacy.py`, libyaml parse; built-in pin 7887fe75 -> 84ab0c02): its
#: `self_sha256` is restored to the P0 sources' value with the method's (DECISION POLE0-CI1-1).
LEGACY_YAML: Final = ("data_source", "legacy-yaml", "1.0.0")
#: The four composed methods whose implementation W3-S3-WO changed after PERF-2
#: (`registry/tokens.py`'s `FLASHES`, W3 rulings §21.3): restored to the P0 sources' value with
#: the method's, as `legacy-yaml` is (W3-MM5-5).
W3_S3_COMPOSED: Final = tuple(
    ("property_method", f"composed.{name}", "1.0.0")
    for name in ("coolprop-heos-v1", "iapws95-v1", "pr-c1-v1", "wilson-ig-v2")
)
#: F6GAP GAP-2 changed wilson-ig-v2's implementation after PERF-2 (`thermo/wilson_ig_v2.py`,
#: rulings §3.2 item 1; F6GAP-PIN-2): restored with the method's, as `legacy-yaml` is (rulings A3
#: §11.2 item 6).
WILSON_V2: Final = ("property_method", "wilson-ig-v2", "1.0.0")
#: F6GAP GAP-1 added `flash:PBETA` to these two methods' `provides` after PERF-2 (rulings §2.5,
#: G1.11): P0's lists are restored, as W3-S3-WO's on `cubic.pr-v1` are (F6GAP rulings A3 §11.2
#: item 6, "adds to `without_perf2` what GAP-1's registry change needs").
F6GAP_PBETA: Final = tuple(
    ("property_method", f"composed.{name}", "1.0.0") for name in ("coolprop-heos-v1", "iapws95-v1")
)
#: F6-WO7d filled `heat_ports` (and `heat_curve`) of these units after PERF-2 (ADR 0065 D11): P0's
#: payloads are restored, and P0's `self_sha256` of every P0 `std.*` unit, whose module sets hold
#: `std/__init__.py`.
F6_WO7D_PAYLOADS: Final = tuple(
    ("unit_model", f"std.{name}", "1.0.0") for name in ("decanter", "flash", "heater")
)
P0_STD: Final = tuple(
    ("unit_model", f"std.{name}", "1.0.0")
    for name in ("compressor", "decanter", "feed", "flash", "heater", "mixer", "pump", "sink",
                 "splitter", "turbine", "valve")
)  # fmt: skip
#: The pack's listing digest, independently verified by codex (PERF-2b-RES).
PACK_LISTING_SHA256: Final = "ad2d52d8bf66ccb35535844e0a1066cd7916600dab2092605c21c8e43266c316"
#: Re-taken on wp/X10G (ruling S1-R2 (a), `max_components`): 384910f3 -> 5f1ec715.
#: wp/X17's own: (ruling LINE07-X17-WO1-R3, `vocab-v2`) 384910f3 -> b5d832cf; (WO3,
#: `methods/compose.py`, X17-WO3-10) -> 83ac9871; (WO5, `resources.py`) -> 26db03eb. Re-taken at
#: the merge of main 2d019182 into wp/X17 (X17-MM): 5f1ec715 (main) / 26db03eb (wp/X17) -> 50e24881.
P0_SNAPSHOT_SHA256: Final = "50e2488173243740f201ac3ab391a7eca612a900139e55d11eacbfecd03a703c"
#: The package version the pin above was taken at: build provenance, held equal (R-1135, RP 7.3).
P0_SNAPSHOT_VERSION: Final = "0.7.0.dev0"
HAS_P0_OBJECTS: Final = (
    subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "-e", f"{reconstruct.P0_SHA}^{{commit}}"],
        capture_output=True,
    ).returncode
    == 0
)
needs_history = pytest.mark.skipif(not HAS_P0_OBJECTS, reason="P0 SHA not in this clone")
needs_pack = pytest.mark.skipif(
    not reconstruct.DEFAULT_PACK.is_dir(),
    reason="pack absent: proof not reproduced here",
)


def _judge(files: list[Path], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = identity_across(files, PROTOCOL)
    return code, capsys.readouterr().out.strip().splitlines()[-1]


def _edited(tmp_path: Path, name: str, edit: Any) -> Path:
    lines = []
    for line in reconstruct.P0_SAMPLES.read_text("utf-8").splitlines():
        sample = json.loads(line)
        lines.append(json.dumps(edit(sample)) if edit(sample) is not None else None)
    path = tmp_path / name
    path.write_text("\n".join(line for line in lines if line is not None) + "\n", "utf-8")
    return path


def test_strict_identity_passes_on_p0_and_fails_on_the_raw_drift(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, line = _judge(list(reconstruct.P0_SETS), capsys)
    assert code == 0, line
    assert "rows=31 expected=31" in line
    code, line = _judge([*reconstruct.P0_SETS, reconstruct.HEAD_SAMPLES], capsys)
    assert code == 1
    assert f"differing={DRIFT} " in line and "missing=- " in line and "presence=- " in line


def test_strict_identity_fails_a_missing_pair(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _edited(tmp_path, "s.jsonl", lambda s: None if s["fixture"] == "F4" else s)
    code, line = _judge([path], capsys)
    assert code == 1 and "missing=F4:cold,F4:warm " in line


def test_strict_identity_fails_a_structural_only_difference(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def edit(sample: dict[str, Any]) -> dict[str, Any]:
        if (sample.get("fixture"), sample.get("kind")) == ("F2", "c1"):
            return sample | {"structural_sha256": "0" * 64}
        return sample

    code, line = _judge([reconstruct.P0_SAMPLES, _edited(tmp_path, "s.jsonl", edit)], capsys)
    assert code == 1 and "differing=F2:c1 " in line


def test_strict_identity_fails_a_wrong_presence_and_a_status_difference(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_structural(sample: dict[str, Any]) -> dict[str, Any]:
        return sample | {"structural_sha256": None} if sample.get("fixture") == "F3" else sample

    code, line = _judge([_edited(tmp_path, "a.jsonl", no_structural)], capsys)
    assert code == 1 and "presence=F3:c1,F3:c2,F3:cold,F3:warm " in line

    def status(sample: dict[str, Any]) -> dict[str, Any]:
        if (sample.get("fixture"), sample.get("kind")) == ("X2", "cold"):
            return sample | {"verification_status": "VERIFIED"}
        return sample

    code, line = _judge([reconstruct.P0_SAMPLES, _edited(tmp_path, "b.jsonl", status)], capsys)
    assert code == 1 and "differing=X2:cold " in line


def test_the_classifier_registers_only_the_registered_moves() -> None:
    method = {
        "kind": "property_method",
        "id": "cubic.pr-v1",
        "version": "1.0.0",
        "self_sha256": "a",
    }
    other = method | {"id": "composed.iapws95-v1"}
    snapshot = {"extensions": [other, method], "registry_sha256": "r"}

    def moves(file: str, before: Any, after: Any) -> list[str | None]:
        return [leaf.move for leaf in reconstruct.diff({file: before}, {file: after})]

    moved = {"extensions": [other, method | {"self_sha256": "b"}], "registry_sha256": "s"}
    assert moves(reconstruct.SNAPSHOT, snapshot, moved) == ["registry_row", "derived"]
    foreign = {"extensions": [other | {"self_sha256": "b"}, method], "registry_sha256": "r"}
    assert moves(reconstruct.SNAPSHOT, snapshot, foreign) == [None]
    versioned = {"extensions": [other, method | {"version": "1.0.1"}], "registry_sha256": "r"}
    assert None in moves(reconstruct.SNAPSHOT, snapshot, versioned)
    certificate = {"model_version": "FSR2-a@1", "checks": [{"tolerance": 1.0}]}
    tolerance = {"model_version": "FSR2-a@1", "checks": [{"tolerance": 2.0}]}
    assert moves("certificate", certificate, certificate | {"model_version": "FSR2-a@2"}) == [
        "model_version"
    ]
    assert moves("certificate", certificate, tolerance) == [None]
    assert moves("certificate", certificate, {**certificate, "checks": [{"tolerance": 1}]}) == [
        None
    ]


def test_the_required_sets_come_from_the_protocol() -> None:
    certificates, bundles = reconstruct.required_sets(
        PROTOCOL, reconstruct.load_samples(reconstruct.HEAD_SAMPLES)
    )
    assert (len(certificates), len(bundles)) == (22, 21)
    assert certificates - bundles == {"F5D-cold-1"} and "F1-replay-1" in bundles
    assert (certificates, bundles) == reconstruct.required_sets(
        PROTOCOL, reconstruct.load_samples(reconstruct.P0_SAMPLES)
    )


def test_a_missing_or_extra_preimage_or_bundle_fails_on_either_side(tmp_path: Path) -> None:
    certificates, bundles = frozenset({"A-cold-1", "B-cold-1"}), frozenset({"A-cold-1"})

    def pack(name: str) -> Path:
        root = tmp_path / name
        for side in ("p0", "head"):
            for key in sorted(certificates):
                (root / side / key).mkdir(parents=True)
                (root / side / key / "preimage.json").write_text("{}", "utf-8")
            (root / side / "A-cold-1" / "bundle").mkdir()
        return root

    def failures(root: Path) -> list[str]:
        verdict = reconstruct.Verdict()
        reconstruct.check_pack(root, certificates, bundles, verdict)
        return verdict.failures

    assert failures(pack("complete")) == []
    for side in ("p0", "head"):
        root = pack(f"no-bundle-{side}")
        (root / side / "A-cold-1" / "bundle").rename(root / "moved")
        assert any(f.startswith(f"pack {side}: bundle set") for f in failures(root))
        root = pack(f"extra-bundle-{side}")
        (root / side / "B-cold-1" / "bundle").mkdir()
        assert any(f.startswith(f"pack {side}: bundle set") for f in failures(root))
        root = pack(f"no-preimage-{side}")
        (root / side / "B-cold-1" / "preimage.json").unlink()
        assert any(f.startswith(f"pack {side}: preimage set") for f in failures(root))
        root = pack(f"extra-preimage-{side}")
        (root / side / "C-cold-1").mkdir()
        (root / side / "C-cold-1" / "preimage.json").write_text("{}", "utf-8")
        assert any(f.startswith(f"pack {side}: preimage set") for f in failures(root))


@needs_history
def test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot() -> None:
    from openflowsheet.canonical import canonical_json

    with tempfile.TemporaryDirectory() as tmp:
        old = reconstruct.sources_at(reconstruct.P0_SHA, Path(tmp))
        e0 = reconstruct.self_at(Path(tmp), [LEGACY_YAML, *W3_S3_COMPOSED, WILSON_V2, *P0_STD])
        pbeta = reconstruct.provides_at(Path(tmp), F6GAP_PBETA)
        heat = reconstruct.payloads_at(Path(tmp), F6_WO7D_PAYLOADS)
    # STAB1-WO1 registered `F5-trials-v2` after PERF-2 (ADR 0064 Amendment 5, D2.11; re-taken on
    # wp/STAB1, ADR 0080 D4): the head holds it, so it is left out with PERF-2's own change.
    # E0 changed `legacy-yaml`'s implementation after PERF-2 (DECISION E0-3): restored with it,
    # as are the four composed methods W3-S3-WO's `registry/tokens.py` moved (W3-MM5-5).
    # W3-WO2b and WO3b registered `std.conversion_reactor` and `std.component_separator` after
    # PERF-2: left out as STAB1's set is. PRISMA-WO2 part 2 changed `cubic.pr-v1`'s declared module
    # set (DECISION PRISMA-WO2-11): P0's set is restored, named (review S3). W3-S3-WO added
    # `flash:PBETA` to its `provides` (W3 rulings §21): P0's list is restored, named (W3-MM5-5).
    # F6GAP GAP-2 changed `wilson-ig-v2`'s implementation (F6GAP-PIN-2): restored with it, as
    # `legacy-yaml` is (F6GAP rulings A3 §11.2 item 6). F6GAP GAP-1 added `flash:PBETA` to two
    # composed methods' `provides` (rulings §2.5): P0's lists are restored, named. X17-WO2 and
    # X17-WO3 registered the two transport sources after PERF-2: left out as W3's units are.
    # F7-WO1 registered the five holdup kinds after PERF-2 (ADR 0066 D3): left out likewise.
    # X13-UNITS registered the two equilibrium reactors after PERF-2 (ADR 0082): left out too.
    # F7-WO7a registered the run kinds and solver routes (ADR 0066 D10): left out likewise.
    later = W3_UNITS | X17_SOURCES | F7_HOLDUP_KINDS | X13_UNITS | F7_RUN_DESCRIPTORS | TX_UNITS
    trials, wo2 = frozenset({STAB1_TRIAL_SET, *later}), "PRISMA-WO2"
    # F6-WO7d filled three P0 units' heat ports (ADR 0065 D11): P0's payloads restored, named.
    moved_by: dict[str, Any] = {"modules_moved_by": wo2, "provides_moved_by": "W3-S3-WO"}
    named: dict[str, Any] = {**moved_by, "payloads_moved": heat}
    restored = reconstruct.without_perf2(old, trials, e0, **named, provides_moved=pbeta)
    pin = (ROOT / "tests/fixtures/registry/builtin-sha256.txt").read_text("utf-8").strip()
    assert restored["head_registry_sha256"] == pin != PRIOR_REGISTRY_PIN
    assert restored["registry_sha256"] == PRIOR_REGISTRY_PIN
    with_stab1 = reconstruct.without_perf2(old, later, e0, **named, provides_moved=pbeta)
    assert with_stab1["registry_sha256"] == WITH_STAB1_REGISTRY_PIN
    unrestored = reconstruct.without_perf2(old, trials, **named, provides_moved=pbeta)
    assert unrestored["registry_sha256"] != PRIOR_REGISTRY_PIN  # E0's move is load-bearing
    unnamed = reconstruct.without_perf2(
        old, trials, e0, provides_moved_by="W3-S3-WO", provides_moved=pbeta, payloads_moved=heat
    )
    assert unnamed["registry_sha256"] != PRIOR_REGISTRY_PIN  # PRISMA-WO2's move is load-bearing
    unprovided = reconstruct.without_perf2(
        old, trials, e0, modules_moved_by=wo2, provides_moved=pbeta, payloads_moved=heat
    )
    assert unprovided["registry_sha256"] != PRIOR_REGISTRY_PIN  # W3-S3-WO's move is load-bearing
    no_wilson = {key: value for key, value in e0.items() if key != WILSON_V2}
    assert (
        reconstruct.without_perf2(old, trials, no_wilson, **named, provides_moved=pbeta)[
            "registry_sha256"
        ]
        != PRIOR_REGISTRY_PIN
    )  # F6GAP GAP-2's move is load-bearing
    assert reconstruct.without_perf2(old, trials, e0, **named)["registry_sha256"] != (
        PRIOR_REGISTRY_PIN
    )  # F6GAP GAP-1's move is load-bearing
    unheated = reconstruct.without_perf2(old, trials, e0, **moved_by, provides_moved=pbeta)
    assert unheated["registry_sha256"] != PRIOR_REGISTRY_PIN  # F6-WO7d's move is load-bearing
    import hashlib

    import openflowsheet

    # R-1135: each descriptor states the live version; only that member is held at the pin's.
    extensions = restored["snapshot"]["extensions"]
    assert {row["distribution_version"] for row in extensions} == {openflowsheet.__version__}
    held = [{**row, "distribution_version": P0_SNAPSHOT_VERSION} for row in extensions]
    snapshot = {**restored["snapshot"], "extensions": held}
    assert hashlib.sha256(canonical_json(snapshot)).hexdigest() == P0_SNAPSHOT_SHA256


@pytest.fixture(scope="module")
def verdict() -> reconstruct.Verdict:
    return reconstruct.prove(reconstruct.DEFAULT_PACK)


@needs_pack
@needs_history
def test_the_reconstruction_reproduces_every_affected_row(verdict: reconstruct.Verdict) -> None:
    assert verdict.ok, verdict.failures[:3]
    rows = [line for line in verdict.lines if line.split()[0].count("-") >= 2]
    assert len(rows) == 22
    assert all("cert[" in row and row.count("REPRODUCED") == 1 + ("bundle[" in row) for row in rows)
    assert sum("bundle[" in row for row in rows) == 21  # F5D has no bundle
    assert verdict.lines[-1].startswith("PASS reconstruction affected=22 F1=7 F5=6 F5D=1 ")


@needs_pack
@needs_history
@pytest.mark.parametrize("name", sorted(reconstruct.CONTROLS))
def test_each_negative_control_makes_the_proof_fail(name: str) -> None:
    controlled = reconstruct.prove(reconstruct.DEFAULT_PACK, reconstruct.CONTROLS[name])
    assert not controlled.ok
    expected = {
        "altered_check_tolerance": "F5D-cold-1 head preimage: text is the sample's fails",
        "different_extension_hash": "STOP F5-cold-1: unregistered leaf artifacts/registry-snapshot",
        "unregistered_version": "S1-U10-cold-1 head preimage: the bundle's certificate bytes",
        "stale_derived_hash": "bundle reconstruction misses P0",
        "missing_row": "X2-cold-1: no preimage in the pack",
        "missing_bundle": "pack head: bundle set is not the required one (missing=['F1-cold-1']",
    }[name]
    assert any(
        failure.startswith(expected) or expected in failure for failure in controlled.failures
    )


def test_the_committed_listing_is_codexs() -> None:
    listing = json.loads(reconstruct.PACK_LISTING.read_text("utf-8"))
    assert listing["listing_sha256"] == PACK_LISTING_SHA256
    assert reconstruct.listing_sha256(listing["files"]) == PACK_LISTING_SHA256
    assert len(listing["files"]) == 542


@needs_pack
def test_a_changed_byte_in_the_pack_fails_the_listing(tmp_path: Path) -> None:
    assert reconstruct.listing_failures(reconstruct.DEFAULT_PACK) == (PACK_LISTING_SHA256, [])
    import shutil

    pack = tmp_path / "pack"
    shutil.copytree(reconstruct.DEFAULT_PACK, pack)
    target = pack / "head/F1-cold-1/bundle" / reconstruct.CERTIFICATE
    data = bytearray(target.read_bytes())
    data[len(data) // 2] ^= 1
    target.write_bytes(bytes(data))
    digest, failures = reconstruct.listing_failures(pack)
    assert digest != PACK_LISTING_SHA256
    assert any("head/F1-cold-1/bundle/artifacts/solution-certificate.json" in f for f in failures)
    assert reconstruct.main(["--check", "--pack", str(pack)]) == 1


def test_check_without_the_pack_never_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert reconstruct.main(["--check", "--pack", str(tmp_path / "absent")]) == 1
    out = capsys.readouterr().out
    assert out.startswith("MISSING pack ") and "PASS" not in out


def test_the_committed_archive_extracts_to_the_committed_listing(tmp_path: Path) -> None:
    assert run.file_sha256(reconstruct.PACK_ARCHIVE) == reconstruct.PACK_ARCHIVE_SHA256
    assert reconstruct.main(["--extract", str(tmp_path / "fresh")]) == 0
    pack = tmp_path / "fresh/pack"
    assert reconstruct.listing_failures(pack) == (PACK_LISTING_SHA256, [])
    assert len(reconstruct.pack_listing(pack)["files"]) == 542
    with pytest.raises(ValueError, match="not a new or empty directory"):
        reconstruct.extract_pack(tmp_path / "fresh")


def _archive(path: Path, member: tarfile.TarInfo, data: bytes = b"x") -> str:
    with tarfile.open(path, "w:xz") as tar:
        tar.addfile(member, io.BytesIO(data) if member.isreg() else None)
    return run.file_sha256(path)


@pytest.mark.parametrize(
    ("name", "kind", "refusal"),
    [
        ("pack/../evil", tarfile.REGTYPE, "outside pack/"),
        ("/pack/evil", tarfile.REGTYPE, "outside pack/"),
        ("other/evil", tarfile.REGTYPE, "outside pack/"),
        ("pack/link", tarfile.SYMTYPE, "not a file or a directory"),
        ("pack/hard", tarfile.LNKTYPE, "not a file or a directory"),
    ],
)
def test_extraction_refuses_an_unsafe_member_or_unpinned_bytes(
    tmp_path: Path, name: str, kind: bytes, refusal: str
) -> None:
    member = tarfile.TarInfo(name)
    member.type, member.size = kind, 1 if kind == tarfile.REGTYPE else 0
    member.linkname = "" if kind == tarfile.REGTYPE else "../../outside"
    archive = tmp_path / "bad.tar.xz"
    digest = _archive(archive, member)
    with pytest.raises(ValueError, match="!= pinned"):
        reconstruct.extract_pack(tmp_path / "a", archive)
    with pytest.raises(ValueError, match=refusal):
        reconstruct.extract_pack(tmp_path / "b", archive, digest)
    assert not (tmp_path / "b").exists() and not (tmp_path / "evil").exists()


@pytest.fixture(scope="module")
def fresh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A new count-mode sample set at this protocol (PERF-2e-2's rules apply): F1 cold and
    replay (v2, bundle), F4 cold (legacy_eo, bundle) and F5D cold (direct, no bundle)."""
    if shutil.which("taskset") is None:
        pytest.skip("the PERF runner pins a core with taskset (Linux only)")
    tmp = tmp_path_factory.mktemp("fresh")
    argv = ["--mode", "count", "--pilot", "--fixture", "F1", "F4", "F5D", "--kinds", "cold"]
    out, work = tmp / "out", tmp / "work"
    assert run.main([*argv, "replay", "--out", str(out), "--work", str(work), "--core", "3"]) == 0
    return out / "samples.jsonl"


#: A registered move (DECISION LINE07-PERF-M-repin, `docs/LINE07_DECISIONS.md` "PERF-M",
#: 2026-12-15): main's VR package (merged into wp/PERF at efaa2a48) adds verifier checks to
#: these certificates: F1 gains `specification.n_feed` and `phase_admissibility.phase_report`;
#: F5D gains `specification.n_I_W`, `specification.n_I_H`, `specification.q_decanter` and
#: `phase_admissibility.phase_report` (VR-3 adds one `specification.*` check per declared spec,
#: VR-2 b9ea5815 the phase report; V-1, V-3). Compared by check id nothing else changes, and `x`
#: is unchanged. count-run3 (the reference) predates VR.
VR_MOVED: Final = {
    "F1-cold-1": "7a977fd3fcc91b47920f5334bce782699a62b844497d634de7fdbf48412cf655",
    "F1-replay-1": "7a977fd3fcc91b47920f5334bce782699a62b844497d634de7fdbf48412cf655",
    "F5D-cold-1": "3136df6e6beff3401e10f4b6a68f312a08313052aaa513ec1d97d0ddaf0c81b1",
}
VR_DIFFERING: Final = "F1:cold,F1:replay,F5D:cold"
#: Re-taken on wp/STAB1 (ADR 0080 D4 and D7.12; the v2 certificates after VR's). F1 (FB-04):
#: `model_version` follows `compiler_sha256` (RR's `phase/multiphase.py`, then STAB1, FL1, VS1),
#: and `stream_point.S1` is judged on its source's claim (ADR 0081 D5: value 1.2e-10 against
#: 3.6e-3, pass as before). F5D: the same provenance and VS1's rows, and `x` moves with FL1's early
#: union (abf7b5d8: 8 of 19 entries, at most 2.4e-15 relative); (id, result) unchanged on both.
STAB1_MOVED: Final = {
    "F1-cold-1": "dcc6c431b058b55d9b0df6fdd170281eed0c36e542d3c63decd0f1f6b17051f2",
    "F1-replay-1": "dcc6c431b058b55d9b0df6fdd170281eed0c36e542d3c63decd0f1f6b17051f2",
    "F5D-cold-1": "940d32a47caa4ff758b1dd76360690ce329e1e1676d58da9689be49f49f9a292",
}
#: Re-taken on wp/STAB1F (the STAB1 review's should-fix 3 edits `material/model.py`, a
#: `COMPILER_MODULES` file): `model_version` follows `compiler_sha256` (b0d3d4ed -> b85bace6),
#: nothing else; (id, result), check values and reasons and `x` unchanged (F5 cold, c1, c2
#: compared field by field against 4b97a0b4, `docs/STAB1_DECISIONS.md` "STAB1F").
STAB1F_MOVED: Final = {
    "F1-cold-1": "ad0e218063aef49dd26c3fdd11b79faaa9960ea36064f71cf99033e97a759fed",
    "F1-replay-1": "ad0e218063aef49dd26c3fdd11b79faaa9960ea36064f71cf99033e97a759fed",
    "F5D-cold-1": "5ee0b9cfa947a115fa68fefbbd270bc985477f233a0b0144ca98d9bc6a151625",
}
#: Re-taken on wp/X10G (WO3, ruling S1-R2): `model_version` follows (a) `data_lock_sha256` and the
#: composed method's descriptor (`methods.json`'s `max_components`), (b) the unit source rows
#: (`units_v2/manifest.py`'s bytes) and (c) `compiler_sha256` (`registry/capability.py`, a5f4c18f);
#: nothing else. `x`, (id, result), check values and reasons equal to 90c1758d's (F5 cold, c1, c2,
#: and the four PERF samples, `docs/X10G_DECISIONS.md`). F4 (legacy) unmoved.
X10G_MOVED: Final = {
    "F1-cold-1": "58e663f9803cd52b4438d5a38adca49849147c3b8993a63e2a602f227c76663e",
    "F1-replay-1": "58e663f9803cd52b4438d5a38adca49849147c3b8993a63e2a602f227c76663e",
    "F5D-cold-1": "6a6e54a562469ba5aa102f3f628f7f8febc8b5a284ef341e930bbbc837ae4eea",
}
#: Re-taken on wp/X10G (X10G-FIX S1, `registry/__init__.py`, a `COMPILER_MODULES` file, validates
#: `max_components` at registration): `model_version` follows `compiler_sha256` (a5f4c18f ->
#: 23b7d596), nothing else; `x`, (id, result), check values and reasons equal to e594304b's (F5
#: cold, c1, c2, and the four PERF samples, `docs/X10G_DECISIONS.md`). F4 (legacy) unmoved.
X10GF_MOVED: Final = {
    "F1-cold-1": "f346e15345ad9c5da563d6c5fbb81cd1e01ad23ddf671d5e57e43e5b8fe71e06",
    "F1-replay-1": "f346e15345ad9c5da563d6c5fbb81cd1e01ad23ddf671d5e57e43e5b8fe71e06",
    "F5D-cold-1": "19b2d87de84c83af72768c379327a7119f3dae374545d763c7d2141416c7662f",
}
#: Re-taken at the merge of main 7c958ae5 into wp/W3 (W3-MM3, `docs/W3_DECISIONS.md` "W3-MM3-1"):
#: `model_version` follows `compiler_sha256` (23b7d596 (main) / b3fc8ab8 (wp/W3) -> 3f01a2e6: W3's
#: seven hashed modules over main's), nothing else; `x`, (id, result), check values and reasons,
#: outcome and refusal equal to main's in 43 of 43 PERF count-pilot samples. F4 (legacy) unmoved.
MERGE_W3_MOVED: Final = {
    "F1-cold-1": "32481bfceef6959390bb6f0882f3a120d206a003b619548954cbcdcd6a0bad5c",
    "F1-replay-1": "32481bfceef6959390bb6f0882f3a120d206a003b619548954cbcdcd6a0bad5c",
    "F5D-cold-1": "6f8b6a2f93471a99ae215b0d111f92abcf34682759b8c537b80efba802353509",
}
#: Re-taken on wp/W3 (W3-WO2a, ADR 0065 Amendment 9-1 to 9-4; `docs/W3_DECISIONS.md` "W3-WO2a"):
#: `model_version` follows `compiler_sha256` (3f01a2e6 -> 61ed3a07: `units_v2/manifest.py`,
#: `units_v2/types.py`, `material/vid.py`, `compile/structure_v2.py`), its configuration label
#: unchanged; `x`, (id, result), check values and reasons, outcome and refusal equal to 0b70b633's
#: in 43 of 43 PERF count-pilot samples. F4 (legacy) unmoved.
W3_WO2A_MOVED: Final = {
    "F1-cold-1": "c5876c2a122f1ebd5819ab4a8c3ddec2d21dc7dcf94d486b15cc0f61f40f92f6",
    "F1-replay-1": "c5876c2a122f1ebd5819ab4a8c3ddec2d21dc7dcf94d486b15cc0f61f40f92f6",
    "F5D-cold-1": "ae6e0d937fc1f9894bc30388937bed41eb4b418faecccaf725d5d67c24b855d7",
}
#: Re-taken on wp/X09 (X09-WO2's saturation route edits `phase/multiphase.py`, a
#: `COMPILER_MODULES` file): `model_version` follows `compiler_sha256` (b85bace6 -> 93fb7943),
#: nothing else; F1's bundle artifacts and F5D's certificate document compared field by field
#: against 00ee594c (only `/model_version` differs), `x` unchanged (`docs/X09_DECISIONS.md`
#: X09-WO2-6). Re-taken by X09-FIX (the review's fix round edits `phase/multiphase.py` again):
#: 93fb7943 -> 0c8e9186, F1 97ddf10f -> 8e3d6af0, F5D 667c4287 -> 0a68b70d; against 9ffba832
#: only `/model_version` differs (and F5D's `structure` source digest), `x` unchanged
#: (X09-FIX-6).
X09_MOVED: Final = {
    "F1-cold-1": "8e3d6af0d191059093bba71788db2da95412fcfa6a3fb0cbedfa8ffcb05d32b9",
    "F1-replay-1": "8e3d6af0d191059093bba71788db2da95412fcfa6a3fb0cbedfa8ffcb05d32b9",
    "F5D-cold-1": "0a68b70d2fb9d9aeac6f524edc9c61ed7cc76d6bc7ac4ea5e9141d75a55e66c3",
}
#: Re-taken on wp/X09's merge of main at ccaee322 (X09-MM-1): `model_version` follows
#: `compiler_sha256` (23b7d596 on main, 0c8e9186 on wp/X09 -> 6fb51d62: main's `registry/` edits
#: and X09's `phase/multiphase.py` together). PERF count pilot (thread pins 1) at ccaee322 and at
#: the merged tree, 43 samples each: x_sha256, checks_sha256, outcome, verification status, Newton
#: and boundary counters and every flash count equal; only timings, paths, flash callers' line
#: numbers, `structural_sha256` and the digests carrying `model_version` differ. F4 (legacy)
#: unmoved.
MERGE_X09_MOVED: Final = {
    "F1-cold-1": "134716c17d8247de7a037f1045f58b4b6536b7478e449d6fbc6ea3045ad6ccfc",
    "F1-replay-1": "134716c17d8247de7a037f1045f58b4b6536b7478e449d6fbc6ea3045ad6ccfc",
    "F5D-cold-1": "74063f7bcce6810af78901ee80ca61b7bdfdb689ca1a8f5cb3d147f89ae4f6ed",
}
#: Re-taken at the merge of main 19626c66 into wp/W3 (W3-MM4, `docs/W3_DECISIONS.md` "W3-MM4-1"):
#: `model_version` follows `compiler_sha256` (6fb51d62 (main) / 61ed3a07 (wp/W3) -> 76de5411:
#: X09's `phase/multiphase.py` with W3's edits to it), nothing else; `x`, (id, result), check
#: values and reasons, outcome and refusal equal to main's in the PERF count pilot. First in the
#: chain, so each key resolves to the merged value. F4 (legacy) unmoved.
MERGE_W3_X09_MOVED: Final = {
    "F1-cold-1": "f2b1546da63615d5a58fb0b575b0169b7256041f428c4662ce09c7817ebed7a6",
    "F1-replay-1": "f2b1546da63615d5a58fb0b575b0169b7256041f428c4662ce09c7817ebed7a6",
    "F5D-cold-1": "34b5a71935b0e1c2acb6023b95a328de03c638c4ed8e3cd5d22430b39af45441",
}
#: Re-taken on wp/PRISMA (PRISMA-WO3: `units/__init__.py`, a `COMPILER_MODULES` file, registers the
#: three isotherm quantity kinds): `model_version` follows `compiler_sha256` (b85bace6 -> 5bff6cc6),
#: nothing else; x, (id, result), `checks_sha256` (values and reasons) and outcomes equal to
#: b2467c1e's in 4 of 4 samples (`docs/PRISMA_DECISIONS.md` "PRISMA-WO3 identity"). F4 (legacy_eo)
#: is unmoved. Re-taken again by PRISMA-WO2 part 1 (`phase/multiphase.py` admits PH with an
#: adsorbed slot; 5bff6cc6 -> 5c333187): F1 2fc83c8f -> a6608b8d, F5D a85d7e16 -> 9b971b01, the same
#: cause and the same equalities against a705632b ("PRISMA-WO2 identity"); and by part 2
#: (`methods/native.py`, `methods/isotherm.py`; 5c333187 -> 530eb2dd): F1 a6608b8d -> 99735123, F5D
#: 9b971b01 -> 82aa6775, against 9430faae ("PRISMA-WO2 identity (part 2)"); and by PRISMA-FIX
#: (`phase/multiphase.py`, `methods/isotherm.py`, `methods/native.py`; 530eb2dd -> d1a99170): F1
#: 99735123 -> aea92107, F5D 82aa6775 -> 611db16b, against 84230a4c ("PRISMA-FIX identity"); and by
#: PRISMA-FIX2 (`material/model.py`, `phase/multiphase.py`, `methods/isotherm.py`; d1a99170 ->
#: bf5e58a7): F1 aea92107 -> f1387559, F5D 611db16b -> ad142c84, against e3fa7781 ("PRISMA-FIX2
#: identity"); and by the merge of main ccaee322 (X10G's and X11's history above; both parents'
#: `COMPILER_MODULES` united, no hashed file edited on both sides; bf5e58a7 and 23b7d596 ->
#: 65cca388): F1 f1387559 (wp/PRISMA) and f346e153 (main) -> fbcc545b, F5D ad142c84 and 19b2d87d
#: -> a49b3065, against main ccaee322 ("PRISMA-MM identity"). Each key resolves here first, to the
#: merged tree's value.
PRISMA_MOVED: Final = {
    "F1-cold-1": "fbcc545b44ba92ba5ff3db4879046fa0d563846adb60bb674acd33cd5c340eb1",
    "F1-replay-1": "fbcc545b44ba92ba5ff3db4879046fa0d563846adb60bb674acd33cd5c340eb1",
    "F5D-cold-1": "a49b30654ba2517153586c0a36c7619c33ac7ee4ba2e8fc41c84eb1f3467c5c4",
}
#: Re-taken on the merge of main 19626c66 (wp/X09) into wp/PRISMA (PRISMA-MM2-1): `model_version`
#: follows `compiler_sha256` (65cca388 on wp/PRISMA, 6fb51d62 on main -> c7f787fd: X09's saturation
#: route and PrISMa's adsorbed phase together in `phase/multiphase.py`): F1 fbcc545b (wp/PRISMA) and
#: 134716c1 (main) -> e0b1c2b9, F5D a49b3065 and 74063f7b -> 20a05f38, against main 19626c66
#: ("PRISMA-MM2 identity"). Each key resolves here first, to the merged tree's value.
PRISMA_MM2_MOVED: Final = {
    "F1-cold-1": "e0b1c2b97957de399665c8f69f0b2b1af94320420eb35f91d285543fc1357f2d",
    "F1-replay-1": "e0b1c2b97957de399665c8f69f0b2b1af94320420eb35f91d285543fc1357f2d",
    "F5D-cold-1": "20a05f38f8d20fa118258a22e2c054af0807820189a2d586a78d9a6ebe4a50bc",
}
#: Re-taken after PRISMA-CI-2 (35c5a203, FINDING PRISMA-CI-3): an annotation-only edit to
#: `material/model.py` moves `compiler_sha256` c7f787fd -> 1a46d3ae and with it `model_version`:
#: F1 e0b1c2b9 -> a3b4ff61, F5D 20a05f38 -> f649dfb7, against 07146909 ("PRISMA-CI-3 identity").
#: Each key resolves here first.
PRISMA_CI3_MOVED: Final = {
    "F1-cold-1": "a3b4ff610a39a5f448beeea62c89a5e4aafefd7063e3f446a02a9a85d28fa767",
    "F1-replay-1": "a3b4ff610a39a5f448beeea62c89a5e4aafefd7063e3f446a02a9a85d28fa767",
    "F5D-cold-1": "f649dfb7f66ae88c40c1f41a591b6b04461e80cc2d7ce5241b94d827c229a965",
}
#: wp/X17's own history. Re-taken on wp/X17 (WO1, ruling LINE07-X17-WO1-R3): `model_version`
#: follows (a) `data_lock_sha256` and the composed method's descriptor and implementation digests
#: (`methods.json`'s `vocabulary.version`, `vocab-v2`), through them the unit source rows (the
#: sides' `method_set_sha256`), and (b) `compiler_sha256` (`methods/vocabulary.py`,
#: `units/__init__.py`: b85bace6 -> c088e230); nothing else. `x`, (id, result), check values and
#: reasons equal to ec3569d7's (F5 cold, c1, c2, and the four PERF samples,
#: `docs/X17_DECISIONS.md` X17-WO1-6). F4 (legacy) unmoved. Re-taken on wp/X17 (WO3, X17-WO3-10):
#: `compiler_sha256` (`methods/compose.py`: c088e230 -> 17feda87) and the composed methods'
#: implementation digests move `model_version` only (F1 a041a302 -> a98b7f8e, F5D 94a18b3a ->
#: ec5be9aa); `x`, outcome, verification status and `checks_sha256` equal to 36658eab's. Re-taken
#: on wp/X17 (WO5, X17-WO5-2: `resources.py`, `compiler_sha256` 17feda87 -> 20810088): F1
#: a98b7f8e -> 338db23f, F5D ec5be9aa -> b8c84579; the same four fields equal to 62d63a0b's.
X17_MOVED: Final = {
    "F1-cold-1": "338db23f67ffa2078d988fbda7bf96ed334908821685398628e3e47aab385ad6",
    "F1-replay-1": "338db23f67ffa2078d988fbda7bf96ed334908821685398628e3e47aab385ad6",
    "F5D-cold-1": "b8c8457922a54681f081750406b714598e19b00e6bcee72a6006ea8f52ac95ac",
}
#: Re-taken at the merge of main 2d019182 into wp/X17 (X17-MM, `docs/X17_DECISIONS.md` "X17-MM
#: identity"): `model_version` follows `compiler_sha256` (4884c0fb (main) / 20810088 (wp/X17) ->
#: 76f2c644) and the composed methods' descriptor and implementation digests (X17's `vocab-v2`,
#: `methods/compose.py`, `resources.py` over main's registry); `x`, (id, result), check values and
#: reasons, outcome and verification status equal to main's in the PERF count pilot. First in the
#: chain, so each key resolves to the merged tree's value. F4 (legacy) unmoved.
MERGE_X17_MOVED: Final = {
    "F1-cold-1": "ab7e9675c9ffeb5d12073e0eedf0d7350f0216bf87d23f3c61ee69337f87bdf8",
    "F1-replay-1": "ab7e9675c9ffeb5d12073e0eedf0d7350f0216bf87d23f3c61ee69337f87bdf8",
    "F5D-cold-1": "b74a4bc7923f45245e9664c882d8656ca66c4cc9b5f374972e67ace4b6e1ebfc",
}
STAB1_X_MOVED: Final = {
    "F5D-cold-1": "8922763883478629fef94c015b1e561db6154538b5fcd73dadccb2cb6e7ae745",
}
#: Re-taken at the merge of main a4c82ef6 (wp/PRISMA) into wp/W3 (W3-MM5, `docs/W3_DECISIONS.md`
#: "W3-MM5-4"): `model_version` follows `compiler_sha256` (1a46d3ae (main) / 4c026e7a (wp/W3) ->
#: ea1fbb08: `material/model.py`, `methods/native.py`, `phase/multiphase.py` edited on both sides),
#: nothing else: F1 a3b4ff61 (main) -> 0a70a0b3, F5D f649dfb7 -> d1e9a415; x, (id, result), check
#: values and reasons, outcome, refusal and Newton counters equal to main's in the PERF count pilot
#: (43 of 43 samples). First in the chain, so each key resolves to the merged value. F4 unmoved.
MERGE_W3_PRISMA_MOVED: Final = {
    "F1-cold-1": "0a70a0b36b7bef413d7bbd05b118651e4f8321dc35ccb88edf800ec6184e9b7d",
    "F1-replay-1": "0a70a0b36b7bef413d7bbd05b118651e4f8321dc35ccb88edf800ec6184e9b7d",
    "F5D-cold-1": "d1e9a4154adc2c2d43d0c63ba5c8c6c9340f3e8c9749f3ddfcb4540b476cbb02",
}
#: Re-taken on wp/PERF-VCM (PERF-VCM-a, `docs/PERF-VCM_DECISIONS.md` "PERF-VCM-PIN-1"):
#: `model_version` follows `compiler_sha256` (ea1fbb08 -> 31cdf471: `phase/reuse.py`,
#: `phase/flash.py`, `methods/native.py`, `material/model.py`), nothing else: F1 0a70a0b3 ->
#: 6476a265, F5D d1e9a415 -> fa29486b; base and head samples equal in x, checks, outcome, status
#: and Newton counters, and F1's certificate and state documents differ in `model_version` alone.
#: F4 unmoved.
PERF_VCM_MOVED: Final = {
    "F1-cold-1": "6476a265d7b9b347956e75517f8faefd793da184b5690ce882cc64a78fe6ffd6",
    "F1-replay-1": "6476a265d7b9b347956e75517f8faefd793da184b5690ce882cc64a78fe6ffd6",
    "F5D-cold-1": "fa29486bc814b1c2004e90f4cf34955366f4b72f9b8fa2c74d42d844105b69b3",
}
#: Re-taken on wp/CH07 (CH07-M1, `docs/CH07_DECISIONS.md` "CH07-M1-PIN", re-taken at
#: "CH07-M1FIX-PIN"): `model_version` follows `compiler_sha256` (31cdf471 -> a96f1e20:
#: `phase/multiphase.py` restructured, `phase/pure_saturation.py` and `phase/rachford_rice.py` split
#: off it, `compile/structure_v2.py`), nothing else: F1 6476a265 -> 35ebf700, F5D fa29486b ->
#: d2fd6a4b; base and head count files equal and samples equal but for digests, paths and the load
#: flag, and F1's certificate document differs in `model_version` alone (its state document byte for
#: byte equal). F4 unmoved. (M1's first take, c3387a9e: F1 643bf051, F5D 01739926.)
CH07_M1_MOVED: Final = {
    "F1-cold-1": "35ebf7008b29d40d126596f2da41cbcc665dca82748232661766afdc3035bab1",
    "F1-replay-1": "35ebf7008b29d40d126596f2da41cbcc665dca82748232661766afdc3035bab1",
    "F5D-cold-1": "d2fd6a4b6c599eaf3eca09abe078f1f90f4d2ef8817112cb296015bc60087c0b",
}
#: Re-taken on wp/CH07 (CH07-M2, `docs/CH07_DECISIONS.md` "CH07-M2-PIN"): `model_version` follows
#: `compiler_sha256` (a96f1e20 -> 30270884: `phase/multiphase.py` set logic and spec flashes
#: restructured), nothing else: F1 35ebf700 -> dc31778f, F5D d2fd6a4b -> ff3ab7d2; base and head
#: count files equal and samples equal but for digests, and F1's certificate document differs in
#: `model_version` alone (its state document byte for byte equal). F4 unmoved.
CH07_M2_MOVED: Final = {
    "F1-cold-1": "dc31778fed7a537c1100c575a6e9925c969510aaf833f768b9b5a7dbd45fdf9c",
    "F1-replay-1": "dc31778fed7a537c1100c575a6e9925c969510aaf833f768b9b5a7dbd45fdf9c",
    "F5D-cold-1": "ff3ab7d2a868fbb9161d24935323246c217069bf5e9b8ea881d6e6baba085baa",
}
#: Re-taken on wp/CH07 (CH07-MM, `docs/CH07_DECISIONS.md` "CH07-MM-PIN"): `model_version` follows
#: `compiler_sha256` (30270884 -> 84ede3cd: `material/model.py` restructured, the early union on
#: `_TCase`, the `methods/cubic_pr.py` comment), nothing else: F1 dc31778f -> 576693d8, F5D
#: ff3ab7d2 -> e4871014; base and head count files equal and samples equal but for digests, and
#: F1's certificate document differs in `model_version` alone (its state document byte for byte
#: equal). F4 unmoved.
CH07_MM_MOVED: Final = {
    "F1-cold-1": "576693d86ed869d2938dacd0778af6fa31b45a4a29670ead48aecb0be9950916",
    "F1-replay-1": "576693d86ed869d2938dacd0778af6fa31b45a4a29670ead48aecb0be9950916",
    "F5D-cold-1": "e487101411e84745afab7527e9cdc013bb67fad78bd92782a7b4068dd32c1278",
}
#: Re-taken on wp/F6GAP (rulings A3 §11.2 item 6, DECISION F6GAP-PIN-3): `model_version` follows
#: `compiler_sha256` (84ede3cd -> 5e6421d3, F6GAP-PIN-1: `phase/flash.py`, GAP-2) and the registry
#: snapshot follows wilson-ig-v2's `self_sha256` (F6GAP-PIN-2), nothing else: F1 576693d8 ->
#: c2fc75c6, F5D e4871014 -> 3ecf8e05; base ba10a9ae and head samples equal in x, checks, outcome,
#: status and counters, and F1's certificate document differs in `model_version` alone. F4 unmoved.
#: Re-taken for GAP-1 (DECISION F6GAP-PIN-6): `model_version` follows `compiler_sha256`
#: (5e6421d3 -> 12bbc29b -> 4884c0fb, F6GAP-PIN-4 and PIN-5: `phase/flash.py`,
#: `phase/fixed_set.py`, `material/model.py`) and the registry follows `flash:PBETA` on two
#: composed methods, nothing else: F1 c2fc75c6 -> c9fa29e7, F5D 3ecf8e05 -> e3910dfe; base
#: 6df291d5 and head ee600685 samples equal in x, checks, outcome, status and counters, count files
#: equal but for wall times, and F1's certificate documents differ in `model_version` alone. F4
#: unmoved.
F6GAP_MOVED: Final = {
    "F1-cold-1": "c9fa29e7efe1ba4be0519c690290e88082a98b78aebec44cf9f9d00b923849f6",
    "F1-replay-1": "c9fa29e7efe1ba4be0519c690290e88082a98b78aebec44cf9f9d00b923849f6",
    "F5D-cold-1": "e3910dfe540b95c1f79dabc14fad2c785c55613eb16485b828f360eba9214758",
}
#: Re-taken on wp/F6-WO7 (F6-WO7s, `docs/F6_DECISIONS.md` "F6-WO7s-PIN"): `model_version` follows
#: `compiler_sha256` (4884c0fb -> 02afedcf: `units_v2/signals.py` added to `COMPILER_MODULES`,
#: `units_v2/compile.py`), nothing else: F1 c9fa29e7 -> e25dce5b, F5D e3910dfe -> 3fc0b77a; base
#: 396ac540 and head 537eb55b count files and samples equal but for the moved digests (the head's
#: `load` flag masked: a busy host), F1's certificate document differs in `model_version` alone, its
#: state document byte for byte equal. F4 unmoved.
F6_WO7S_MOVED: Final = {
    "F1-cold-1": "e25dce5bf0cbb9ffde0495295f4e474c9390aaade7be53e8ce6ef87e79263aa6",
    "F1-replay-1": "e25dce5bf0cbb9ffde0495295f4e474c9390aaade7be53e8ce6ef87e79263aa6",
    "F5D-cold-1": "3fc0b77ac61c1e15a7209fa730c0e3cb63f376ce31da49059987ecb4385e14a3",
}
#: Re-taken on wp/F6-WO7 (F6-WO7b1, `docs/F6_DECISIONS.md` "F6-WO7b1-PIN"): `model_version` follows
#: `compiler_sha256` (02afedcf -> b417e4ec: port-ended signals in `units_v2/signals.py`,
#: `units_v2/compile.py`, `units_v2/types.py`), nothing else: F1 e25dce5b -> 59ea58c9, F5D
#: 3fc0b77a -> 43a28ffb; base 97c38e33 and head 8718492a count files and samples equal but for the
#: moved digests, F1's certificate document differs in `model_version` alone, its state document
#: byte for byte equal. F4 unmoved.
F6_WO7B_MOVED: Final = {
    "F1-cold-1": "59ea58c9e4535d17f00b135c2210f6d36af8167ff7b2cf91087cbececff7fd5c",
    "F1-replay-1": "59ea58c9e4535d17f00b135c2210f6d36af8167ff7b2cf91087cbececff7fd5c",
    "F5D-cold-1": "43a28ffbc20704fb7b1a5730e4781b5263d8c8a0c345931506bc16711f074404",
}
#: Re-taken on wp/F6-WO7 (F6-WO7b2, `docs/F6_DECISIONS.md` "F6-WO7b2-PIN"): `model_version` follows
#: `compiler_sha256` (b417e4ec -> 973c1959: `units_v2/compile.py`'s `_lowered_probes`, a paydown
#: without behaviour change), nothing else: F1 59ea58c9 -> 0f9cd36b, F5D 43a28ffb -> 2ba9b3b7; base
#: 5df1a8fa and head 27f4d3da count files and samples equal but for the moved digests, x_sha256 and
#: checks_sha256 equal on all four. F4 unmoved.
F6_WO7B2_MOVED: Final = {
    "F1-cold-1": "0f9cd36b3cad89aba1feda33016eabfcc7c108733acb8b3ce30e8fd34c057fea",
    "F1-replay-1": "0f9cd36b3cad89aba1feda33016eabfcc7c108733acb8b3ce30e8fd34c057fea",
    "F5D-cold-1": "2ba9b3b738672d0ca3289e55e6b8edd633740cc0a1cf89d81a209d19169d3931",
}
#: Re-taken on wp/F6-WO7 (F6-WO7c, `docs/F6_DECISIONS.md` "F6-WO7c-PIN"): `model_version` follows
#: `compiler_sha256` (973c1959 -> 53a88e26: `units_v2/energy.py` and `units_v2/compile.py`, energy
#: connections, which no fixture has), nothing else: F1 0f9cd36b -> 81148196, F5D 2ba9b3b7 ->
#: 65ac5d73; base 064bb3bd and head 87173a8d count files and samples equal but for the moved
#: digests, x_sha256 and checks_sha256 equal on all four. F4 unmoved.
F6_WO7C_MOVED: Final = {
    "F1-cold-1": "81148196f717fcb75945218e3418891d00dc65f0dc889c6b891f9f8b1280f86b",
    "F1-replay-1": "81148196f717fcb75945218e3418891d00dc65f0dc889c6b891f9f8b1280f86b",
    "F5D-cold-1": "65ac5d7326e518b8dc5813607522c6a46678909fd9daf2c86051baf57a155d4e",
}
#: Re-taken on wp/F6-WO7 (F6-WO7d, `docs/F6_DECISIONS.md` "F6-WO7d-PIN"): `model_version` follows
#: `compiler_sha256` (53a88e26 -> cd38a253: `units_v2/manifest.py`, ADR 0065 D11's `heat_ports`
#: rules) and the `std.*` descriptors, nothing else: F1 81148196 -> 35dceaf0, F5D 65ac5d73 ->
#: 9fe9d3f0; x_sha256 and checks_sha256 equal on all four samples at f5a20438 and e6f09c12. F4
#: unmoved.
F6_WO7D_MOVED: Final = {
    "F1-cold-1": "35dceaf03dd5a5bd154772bd73f70de154a9be768506a95923d0fe15b1a72e79",
    "F1-replay-1": "35dceaf03dd5a5bd154772bd73f70de154a9be768506a95923d0fe15b1a72e79",
    "F5D-cold-1": "9fe9d3f08d24017c9074f877003d247f6b78a6b4146d5382126e1d402ae8d94b",
}
#: Re-taken on wp/F6-WO8 (`docs/F6_DECISIONS.md` "F6-WO8-1"): `model_version` follows
#: `compiler_sha256` (973c1959 -> f530ce11: owner paths in `material/layout.py` and
#: `units_v2/compile.py`, whose `compile_units` takes the `template` sources, ADR 0065 D13), nothing
#: else: F1 0f9cd36b -> 47a6b4d2, F5D 2ba9b3b7 -> 666315a4; base b8b45106 and head count samples
#: equal but for those digests, times and F1's `structural_sha256` (it reads `model_version`),
#: x_sha256 and checks_sha256 equal on all four.
F6_WO8_MOVED: Final = {
    "F1-cold-1": "47a6b4d263b5670ddc1f1fc4210b78b00abe19d9a6f85b2b6a5ecb05f9aedfa4",
    "F1-replay-1": "47a6b4d263b5670ddc1f1fc4210b78b00abe19d9a6f85b2b6a5ecb05f9aedfa4",
    "F5D-cold-1": "666315a4d947ad2ab8aabdc94506f87bbe2f643a5503d7780aee68747ac684ff",
}
#: Re-taken on wp/F6-WO7 (LINE07-F6-MM, `docs/F6_DECISIONS.md` "F6-MM-PIN"): the merge of wp/F6-WO8.
#: `model_version` follows `compiler_sha256` (cd38a253 and f530ce11 -> d9db315e: both causes),
#: nothing else: F1 35dceaf0 / 47a6b4d2 -> e4099543, F5D 9fe9d3f0 / 666315a4 -> 538ebf24; x_sha256,
#: checks_sha256 and counts equal to both sides' on all four samples. F4 unmoved.
F6_MM_MOVED: Final = {
    "F1-cold-1": "e40995435ae28ba5754c2ae4aafaef5a3d56a2b411dbfd95b56280bdfec4aa9d",
    "F1-replay-1": "e40995435ae28ba5754c2ae4aafaef5a3d56a2b411dbfd95b56280bdfec4aa9d",
    "F5D-cold-1": "538ebf247105791121c5cafcaf4e91bd23a653fd189ea6289f2a5dd8437b2376",
}
#: Re-taken on wp/F6-WO7 (F6-WO9a, `docs/F6_DECISIONS.md` "F6-WO9a-PIN"): `model_version` follows
#: `compiler_sha256` (d9db315e -> e6f21188: `registry/__init__.py`, L07-SPEC1 O-FR-2), nothing else:
#: F1 e4099543 -> a0312874, F5D 538ebf24 -> 49000127; x_sha256, checks_sha256 and counts equal on
#: all four samples, and the old pins hold with d9db315e forced. F4 unmoved.
F6_WO9A_MOVED: Final = {
    "F1-cold-1": "a0312874982d458dab93dd5911bae854e5d9e5cb2e775ea19fe2fe79f1b322e1",
    "F1-replay-1": "a0312874982d458dab93dd5911bae854e5d9e5cb2e775ea19fe2fe79f1b322e1",
    "F5D-cold-1": "49000127b097d695f0d4b01d4ba18e0b839d2c458d065e185f425012d47b8a77",
}
#: Re-taken once on wp/F6-INT (F6-SATB, `docs/F6_DECISIONS.md` "F6-SATB-PIN"), two causes:
#: `model_version` follows `compiler_sha256` (e6f21188 -> a5192e85: F6-FIX and F6-SAT ruling 1), and
#: the turbine's `bounds_and_domain.<unit>.work` records its work row's tolerance (F6-SAT-F2). With
#: e6f21188 forced and that tolerance 0 the samples give the pins above; x_sha256, checks_sha256 and
#: every count are equal on all four. F4 unmoved.
F6_SATB_MOVED: Final = {
    "F1-cold-1": "bb2deaa6fabc1dd9093e881751347205fb7bac884f7f0eb65f72787653715ba8",
    "F1-replay-1": "bb2deaa6fabc1dd9093e881751347205fb7bac884f7f0eb65f72787653715ba8",
    "F5D-cold-1": "e19825272a0988b6f6970946eaf8ab57a1b19b99909cb27e66d1a0ba7b223f58",
}
#: Re-taken for X27-WO2 (`docs/X27_DECISIONS.md` "X27-WO2-PIN"): `model_version` follows
#: `compiler_sha256` (70343f4a -> 9e2ddf9f), nothing else: with 70343f4a forced every sample keeps
#: the pin below, x_sha256 equal on all four. F4 unmoved.
X27_WO2_MOVED: Final = {
    "F1-cold-1": "481d31d73849afed9790b2175e53ad87dbfe155503312c6708971b46529133e4",
    "F1-replay-1": "481d31d73849afed9790b2175e53ad87dbfe155503312c6708971b46529133e4",
    "F5D-cold-1": "2a21bfcfa5174c20de6e778b424de5ddc03454db0659bf7504e2a5262b9d9a0e",
}
#: Re-taken for CH08 (`docs/CH08_DECISIONS.md` "CH08-PIN"): `model_version` follows
#: `compiler_sha256` (7b22066b -> 70343f4a), nothing else: with 7b22066b forced every sample keeps
#: the pin below, x_sha256 equal on all four. F4 unmoved.
CH08_MOVED: Final = {
    "F1-cold-1": "c49f33c1f7b9ed0c26b6c644ca904f0d85964a276f385ae5c0f320195822a683",
    "F1-replay-1": "c49f33c1f7b9ed0c26b6c644ca904f0d85964a276f385ae5c0f320195822a683",
    "F5D-cold-1": "6a35a90b2241e8c7f087ffd5146de4ba9ef788ef729c1653b4c9eb860decf119",
}
#: Re-taken for X27-WO1 (`docs/X27_DECISIONS.md` "X27-WO1-PIN"): `model_version` follows
#: `compiler_sha256` (70343f4a -> d76c30c6), nothing else: with `units_v2/{binding,types}.py` of
#: 70343f4a every sample keeps CH08's pin, x_sha256 equal on all four. F4 unmoved.
X27_MOVED: Final = {
    "F1-cold-1": "6f9e3c5923c78b9f2708d9214dc8c5dbf067bb92d1e4b459b151fb290e8df019",
    "F1-replay-1": "6f9e3c5923c78b9f2708d9214dc8c5dbf067bb92d1e4b459b151fb290e8df019",
    "F5D-cold-1": "d5e976b4f107d75430d1bba07f02667eb0697e4df7a0c7261d5762327b8e8c92",
}
#: Re-taken for TX-MRG (`docs/TX_DECISIONS.md` "TX-MRG-PIN"), the merge of `main` into TX.
#: `model_version` follows `compiler_sha256` (875b9656 -> 7b22066b), nothing else: with `main`'s
#: source hashes and module set forced every sample keeps the pin below, x_sha256 equal on all four.
#: F4 unmoved.
TX_MRG_MOVED: Final = {
    "F1-cold-1": "c21e028c034e3628df34c4325b7341387029b312b1df8edfb4de44ff85976154",
    "F1-replay-1": "c21e028c034e3628df34c4325b7341387029b312b1df8edfb4de44ff85976154",
    "F5D-cold-1": "0d3e0276f93380462dafcdefaa4cd6ce675b91c5426c587e84019c4cd8469cd7",
}
#: Re-taken for SCALE-B2 (`docs/PERF_DECISIONS.md` "SCALE-B2-PIN"): `model_version` follows
#: `compiler_sha256` (ff700815 -> 875b9656) and, in F5D, `cubic.pr-v1`'s `self_sha256`, nothing
#: else: with the old source hashes and module set forced every sample keeps the pin below, x_sha256
#: equal on all four. F4 unmoved.
SCALE_B2_MOVED: Final = {
    "F1-cold-1": "ecb4569aa9e9bdf2aadcbffe8c521bb47fca3dc1f876066309b9dda1317a41e2",
    "F1-replay-1": "ecb4569aa9e9bdf2aadcbffe8c521bb47fca3dc1f876066309b9dda1317a41e2",
    "F5D-cold-1": "d341a041b5449873c58afe8d34a7d98e560aad20f40e34888464f500fe056d66",
}
#: Re-taken for F7-MRG (`docs/F7_DECISIONS.md` "F7-MRG-PIN"), the merge of X13 into F7. The tables
#: below are the histories of the two sides since fbd0293b, F7's first. `model_version` follows
#: `compiler_sha256` (e20fb280 (F7) and 3af63d52 (X13) -> ff700815), nothing else: with either
#: side's source hashes and module set forced every sample keeps that side's newest pin, x_sha256
#: equal on all four. F4 unmoved.
F7_MRG_MOVED: Final = {
    "F1-cold-1": "a98e386b7e973dd258566c4802f14967fe8d5e7150c3266d6d2bdb381b7a9a5a",
    "F1-replay-1": "a98e386b7e973dd258566c4802f14967fe8d5e7150c3266d6d2bdb381b7a9a5a",
    "F5D-cold-1": "d125a7c3f8fff1ccfbb3478644af3ea736b91d3993b5b61266a042f1623f03f9",
}
#: Re-taken for F7-FIX-B (`docs/F7_DECISIONS.md` "F7-FIX-B-PIN"): `model_version` follows
#: `compiler_sha256` (aaf8915b -> e20fb280), nothing else: with the old source hashes forced every
#: sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_FIX_B_MOVED: Final = {
    "F1-cold-1": "b7e4633a5f28f1776054f2e27efa35ca6b592612cf45f4b81c9d30eb2e53f9a5",
    "F1-replay-1": "b7e4633a5f28f1776054f2e27efa35ca6b592612cf45f4b81c9d30eb2e53f9a5",
    "F5D-cold-1": "d385d81ef9e1330af3cedcd2a6e596e837106bad2fb6126d7d7314f7c40bc1ba",
}
#: Re-taken for F7-FIX-A (`docs/F7_DECISIONS.md` "F7-FIX-A-PIN"): `model_version` follows
#: `compiler_sha256` (97cd71c4 -> aaf8915b), nothing else: with the old source hashes and module
#: set forced every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_FIX_A_MOVED: Final = {
    "F1-cold-1": "d2fbaf54f13017cf127981258530f27383c3c640ae459dd94887c06e2c59a35e",
    "F1-replay-1": "d2fbaf54f13017cf127981258530f27383c3c640ae459dd94887c06e2c59a35e",
    "F5D-cold-1": "a8646ba02d6f6df84a462ee00646e34d141802a1aee01ca3bccc716529820321",
}
#: Re-taken for F7-WO6e (`docs/F7_DECISIONS.md` "F7-WO6e-PIN"): `model_version` follows
#: `compiler_sha256` (1bde9fd1 -> 97cd71c4), nothing else: with c7823f51d's hashes of
#: `units_v2/{manifest,types}.py` forced every sample keeps the pin below, x_sha256 equal on all
#: four. F4 unmoved.
F7_WO6E_MOVED: Final = {
    "F1-cold-1": "82e4e2070cf178f40d557bd17ae223a6cc32c6aa94ea07065027501e2a8a5fa8",
    "F1-replay-1": "82e4e2070cf178f40d557bd17ae223a6cc32c6aa94ea07065027501e2a8a5fa8",
    "F5D-cold-1": "2bb4524d3a5046897915a22da8600a6a18a26492ff539510a80be612610c8120",
}
#: Re-taken for F7-WO7a (`docs/F7_DECISIONS.md` "F7-WO7a-PIN"): `model_version` follows
#: `compiler_sha256` (9c4954a2 -> 1bde9fd1) and the `implementation_sha256` of the `composed.*`
#: rows, both through `registry/descriptor.py`; nothing else: with 35499b0a3's hash of that file
#: forced every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_WO7A_MOVED: Final = {
    "F1-cold-1": "6f0d92cf5e8ba9f3915907da32e83c163741ec19f7d9f276788354c6a732ae3c",
    "F1-replay-1": "6f0d92cf5e8ba9f3915907da32e83c163741ec19f7d9f276788354c6a732ae3c",
    "F5D-cold-1": "5c6067781d05a44776095f8acdb62a03f55aa2275a934c027b209f1d0e8ff3ab",
}
#: Re-taken for F7-WO5 (`docs/F7_DECISIONS.md` "F7-WO5-PIN"): `model_version` follows
#: `compiler_sha256` (fbd0293b -> 9c4954a2), nothing else: with the old compiler digest forced every
#: sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_WO5_MOVED: Final = {
    "F1-cold-1": "2459af1a1646bd2f8c947a9cbd29af769fbe4f399d7b0e181a004a80513d704d",
    "F1-replay-1": "2459af1a1646bd2f8c947a9cbd29af769fbe4f399d7b0e181a004a80513d704d",
    "F5D-cold-1": "4b260a2e682c6d20cc1705ecdced81644f8b4eccd5381ec947c38121a4d1dcd9",
}
#: Re-taken for X13-CLOSE2 (`docs/X13_DECISIONS.md` "X13-CLOSE2-PIN"): `model_version` follows
#: `compiler_sha256` (0584013d -> 3af63d52), nothing else: `units_v2/manifest.py` is the one source
#: file that differs from a71357ffa, where every pin held; x_sha256 equal on all four. F4 unmoved.
X13_CLOSE2_MOVED: Final = {
    "F1-cold-1": "27f83535da70d885b2cfbb91287cb0cbb9538ddbe90785dc7a66972ed22d3852",
    "F1-replay-1": "27f83535da70d885b2cfbb91287cb0cbb9538ddbe90785dc7a66972ed22d3852",
    "F5D-cold-1": "132d9c7f6be1cc2c3fe0840d64baf5947a75137c960c0671551fed53df496454",
}
#: Re-taken for X13-WO10 (`docs/X13_DECISIONS.md` "X13-WO10-PIN"): `model_version` follows
#: `compiler_sha256` (d44d603b -> 0584013d), nothing else: with the source hashes of 170e08a4a and
#: its module set every sample keeps `X13_WO3E_MOVED`, x_sha256 equal on all four. F4 unmoved.
X13_WO10_MOVED: Final = {
    "F1-cold-1": "18f3bdbe936689f31abe76da4293120b629d767b1e7a78e7100a0572599c7057",
    "F1-replay-1": "18f3bdbe936689f31abe76da4293120b629d767b1e7a78e7100a0572599c7057",
    "F5D-cold-1": "a684656c628dd6cd66f1339747a2a764c17f795e521dd47ec894d6cd843b621c",
}
#: Re-taken for X13-WO9 (`docs/X13_DECISIONS.md` "X13-WO9-PIN"): `model_version` follows
#: `compiler_sha256` (0c438136 -> d44d603b), nothing else: with the source hashes of 170e08a4a and
#: its module set every sample keeps `X13_WO3E_MOVED`, x_sha256 equal on all four. F4 unmoved.
X13_WO9_MOVED: Final = {
    "F1-cold-1": "4f4af157e22d1a7b595097721f29c7a0c640e1182d7496e755029635d651bb92",
    "F1-replay-1": "4f4af157e22d1a7b595097721f29c7a0c640e1182d7496e755029635d651bb92",
    "F5D-cold-1": "66121ddcab7ad680c1776bb257590c1d766f365e634a712e9da8404c5e8e2afd",
}
#: Re-taken for X13-UNITS part 3 (`docs/X13_DECISIONS.md` "X13-UNITS-PIN3"): `model_version` follows
#: `compiler_sha256` (004d78b0 -> 0c438136), nothing else: with the source hashes of 170e08a4a and
#: its module set every sample keeps `X13_WO3E_MOVED`, x_sha256 equal on all four. F4 unmoved.
X13_UNITS3_MOVED: Final = {
    "F1-cold-1": "05ebe7f37a114f6bfd6bed71786991debef67befc3a9a3f37c6797af726e582d",
    "F1-replay-1": "05ebe7f37a114f6bfd6bed71786991debef67befc3a9a3f37c6797af726e582d",
    "F5D-cold-1": "0fafa7cc0fb22bd93a528f299c2460441fb7c45983f936ca312aae26d0a4876c",
}
#: Re-taken for X13-UNITS part 2 (`docs/X13_DECISIONS.md` "X13-UNITS-PIN2"): `model_version` follows
#: `compiler_sha256` (a8be83c1 -> 004d78b0), nothing else: with the source hashes of 170e08a4a and
#: its module set every sample keeps `X13_WO3E_MOVED`, x_sha256 equal on all four. F4 unmoved.
X13_UNITS2_MOVED: Final = {
    "F1-cold-1": "2b99d15c64e085a57a1c3afdc8f1786551f1c581de950f9ae3c517c3b06df4e7",
    "F1-replay-1": "2b99d15c64e085a57a1c3afdc8f1786551f1c581de950f9ae3c517c3b06df4e7",
    "F5D-cold-1": "353f676842ceebfbeaa90620c0645d99a285ca99027672eaca30d1643280dd3d",
}
#: Re-taken for X13-UNITS (`docs/X13_DECISIONS.md` "X13-UNITS-PIN"): `model_version` follows
#: `compiler_sha256` (a77655f2 -> a8be83c1), nothing else: with the base tree's source hashes every
#: sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
X13_UNITS_MOVED: Final = {
    "F1-cold-1": "00171f33c477f59c0034882b3d3f0ce4ba9ab13c03f87594ee209c23c2068581",
    "F1-replay-1": "00171f33c477f59c0034882b3d3f0ce4ba9ab13c03f87594ee209c23c2068581",
    "F5D-cold-1": "97fd1e37b42ba4947cfce21cbadc6530f6dbbf3d458154ebfb15dce2743249e6",
}
#: Re-taken for X13-WO3e (`docs/X13_DECISIONS.md` "X13-WO3e-PIN"): `model_version` follows
#: `compiler_sha256` (fbd0293b -> a77655f2), nothing else: with wp/F7's source hashes and module set
#: every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
X13_WO3E_MOVED: Final = {
    "F1-cold-1": "f491d60883628b57b91308d139832bb633e9bcb684412b2cc4844d98cdbc924f",
    "F1-replay-1": "f491d60883628b57b91308d139832bb633e9bcb684412b2cc4844d98cdbc924f",
    "F5D-cold-1": "7a4eb1f9c9b9512797b306fe1d53a4293cc428dd34a9fc0fd8468e8387902e56",
}
#: Re-taken for F7-WO2c (`docs/F7_DECISIONS.md` "F7-WO2c-PIN"): `model_version` follows
#: `compiler_sha256` (fdb84c4b -> fbd0293b), nothing else: with the base tree's source hashes and
#: module set every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_WO2C_MOVED: Final = {
    "F1-cold-1": "59d553ba145bff6938317f8aea16d01221a474b9486a87b61c035e9bb4f2993d",
    "F1-replay-1": "59d553ba145bff6938317f8aea16d01221a474b9486a87b61c035e9bb4f2993d",
    "F5D-cold-1": "a23cb881f8e88018112c07d5f418377fccd7ec6046ec24d5a988d3c919a29e29",
}
#: Re-taken for F7-WO4 (`docs/F7_DECISIONS.md` "F7-WO4-PIN"): `model_version` follows
#: `compiler_sha256` (e9f207f5 -> fdb84c4b), nothing else: with the base tree's source hashes and
#: module set every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_WO4_MOVED: Final = {
    "F1-cold-1": "3b3cee6cd0c95839a678d436e77a1759a586256af380a1798150f1a09e5989c4",
    "F1-replay-1": "3b3cee6cd0c95839a678d436e77a1759a586256af380a1798150f1a09e5989c4",
    "F5D-cold-1": "ad48145bd9a7eaa38a34433b774a247d907cb3f87ef970682b818620f29e8e7a",
}
#: Re-taken for F7-WO2a (`docs/F7_DECISIONS.md` "F7-WO2a-PIN"): `model_version` follows
#: `compiler_sha256` (2a5ffb57 -> e9f207f5), nothing else: with the base tree's source hashes and
#: module set every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_WO2A_MOVED: Final = {
    "F1-cold-1": "0be2b7970248d5465b609ad5ca9292db6e6a1945fb88bc2a66493b69155da658",
    "F1-replay-1": "0be2b7970248d5465b609ad5ca9292db6e6a1945fb88bc2a66493b69155da658",
    "F5D-cold-1": "71371baef59a3758cacb45781cde28705221d7746b6f71dfe16dfa8a79803626",
}
#: Re-taken on wp/F7 (F7-WO1, `docs/F7_DECISIONS.md` "F7-WO1-PIN2"): `model_version` follows
#: `compiler_sha256` (1d8b9be7 -> 2a5ffb57) and the `implementation_sha256` of the `composed.*`
#: rows, whose sets hold `compiled.py` and `registry/descriptor.py`; nothing else: with the base
#: tree's source hashes every sample keeps the pin below, x_sha256 equal on all four. F4 unmoved.
F7_WO1_MOVED: Final = {
    "F1-cold-1": "50705c43018a2800f593b2c6490c22410990fe12dee63eddd118c21fdec48bf9",
    "F1-replay-1": "50705c43018a2800f593b2c6490c22410990fe12dee63eddd118c21fdec48bf9",
    "F5D-cold-1": "f618066eefd32b8508aa8b9941357d2668e3f000b0f7e7365bd5561178d9d8fa",
}
#: Re-taken once at the merged F6 head (F6-INTEG3, `docs/F6_DECISIONS.md` "F6-INTEG3-PIN"): F4, F5
#: and X17 merged into wp/F6-INT. `model_version` follows `compiler_sha256` (a5192e85 -> 1d8b9be7)
#: and the method rows' `implementation_sha256` (`composed.iapws95-v1` ba6fd3dd -> eac2a284,
#: `cubic.pr-v1` 399a1f2f -> e9fd673b), nothing else: with the old compiler digest and rows forced
#: at the head F1 cold and F5D give the pins above; x_sha256, checks_sha256 and every count are
#: equal on the three cold samples, and F1's replay has its cold run's digest. F4 unmoved.
F6_INTEG3_MOVED: Final = {
    "F1-cold-1": "72d5b2da727097ac087fe34781637a556f1ee95ac4341c78dabc0a40984db06d",
    "F1-replay-1": "72d5b2da727097ac087fe34781637a556f1ee95ac4341c78dabc0a40984db06d",
    "F5D-cold-1": "f005da0e6b2d11b31446e7e5c496740ff849ff0f74f8867eb158e5359ad4ebfc",
}
#: Re-taken for F5-W5 and F5-W5b (DECISION F5-W5b-6): `model_version` follows `compiler_sha256`
#: (4884c0fb -> c4276c09: `phase/exclusion.py` new, read by `phase/multiphase.py`,
#: `phase/stability.py`, `phase/trials.py`), nothing else: with the old compiler digest forced,
#: every sample keeps its previous digest. F1 c9fa29e7 -> e060e2d0, F5D e3910dfe -> f0574da1.
F5W5_MOVED: Final = {
    "F1-cold-1": "e060e2d008faa7cc2f0851de20732f71428a7b7d94c349aa448223d0ea883bda",
    "F1-replay-1": "e060e2d008faa7cc2f0851de20732f71428a7b7d94c349aa448223d0ea883bda",
    "F5D-cold-1": "f0574da1bbd47078b0cc36dfe1d92a13a7309f862e4a208aa3e51f8f68a22d73",
}
#: Re-taken for F5-FIX (DECISION F5-FIX-3): `model_version` follows `compiler_sha256`
#: (c4276c09 -> 86e9df42: `phase/exclusion.py` `unconfined`, F5 review M-3), nothing else: with
#: the old compiler digest forced, every sample keeps its previous digest. F1 e060e2d0 ->
#: 17d9685b, F5D f0574da1 -> 6b449e9b.
F5FIX_MOVED: Final = {
    "F1-cold-1": "17d9685b3fbbc23de120f22d3120408b9847546837f4e83a6e0d7cf59af64873",
    "F1-replay-1": "17d9685b3fbbc23de120f22d3120408b9847546837f4e83a6e0d7cf59af64873",
    "F5D-cold-1": "6b449e9b6ee916348cce245249b9572aab684618a7d3907dbf4ea52e8f3693f4",
}
#: Re-taken at the merge of main c7d43871 into wp/F5-W3 (F5-MM, `docs/F5_DECISIONS.md` "F5-MM"):
#: `model_version` follows `compiler_sha256` (86e9df42 (F5) / 76f2c644 (main) -> c8dca8b1: F5's
#: `phase/` changes over main's modules), nothing else: with the old compiler digest forced, main's
#: digests hold.
MERGE_F5_MAIN_MOVED: Final = {
    "F1-cold-1": "f084a2ec173b42cfacd618f4411f7726e0e7a25ee3d1a1fcbafbed7a5c728283",
    "F1-replay-1": "f084a2ec173b42cfacd618f4411f7726e0e7a25ee3d1a1fcbafbed7a5c728283",
    "F5D-cold-1": "880cfda2e3ec3326fb20d81d110e79ee03ccb6a327ac30eb0551b9fe557b510e",
}
#: Re-taken on wp/F4-WO4b (F4-WO4c, F4-BND §5, `docs/F4_DECISIONS.md` "F4-WO4c-PIN"):
#: `model_version` follows `compiler_sha256` (4884c0fb -> ca840fff: `material/model.py`,
#: `units_v2/compile.py`), nothing else: F1 c9fa29e7 -> 9103b405, F5D e3910dfe -> 0000a511; x
#: digests unchanged (F1 c57f3626, F5D 89227638), F1's bundle certificate differs from ad3d9416's in
#: `model_version` alone and its state document is byte for byte equal. F4 unmoved.
F4WO4C_MOVED: Final = {
    "F1-cold-1": "9103b405ef6826438d28176eecd130e33e155e0ef06bddc935bb00875fe2b3c3",
    "F1-replay-1": "9103b405ef6826438d28176eecd130e33e155e0ef06bddc935bb00875fe2b3c3",
    "F5D-cold-1": "0000a51114e14e6c9d1748b79595227ba4c6bd6766e66fa74784d2d21ccc13f7",
}
#: Re-taken on wp/F4-WO4b (F4-WO6a, `docs/F4_DECISIONS.md` "F4-WO6a-PIN"): `model_version` follows
#: `compiler_sha256` (ca840fff -> 32e29090: `phase/stability.py`), nothing else: F1 9103b405 ->
#: 3cbba69b, F5D 0000a511 -> 11c8042b; x digests unchanged, F4 unmoved.
F4WO6A_MOVED: Final = {
    "F1-cold-1": "3cbba69b7aca506b45c976017a8fe6999f7529dcef15d96e8721aac1437e1162",
    "F1-replay-1": "3cbba69b7aca506b45c976017a8fe6999f7529dcef15d96e8721aac1437e1162",
    "F5D-cold-1": "11c8042bc956dbb3ddf18e178946b62777ce1e013fb45e34991c86ea52c492b1",
}
#: Re-taken on wp/F4-WO4b (F4-FIX S-1 (a), `docs/F4_DECISIONS.md` "F4-FIX-PIN"): `model_version`
#: follows `compiler_sha256` (32e29090 -> a061bd49: `methods/convention.py`) and the lock's
#: `implementation_sha256` rows, nothing else: F1 3cbba69b -> 0fa1e1b2, F5D 11c8042b -> 8db4e664; x
#: digests unchanged, F4 unmoved.
F4FIX_MOVED: Final = {
    "F1-cold-1": "0fa1e1b294dfda42ff926a5d5c830509a1e17240b912c12caf3e4d8a3c0d0c30",
    "F1-replay-1": "0fa1e1b294dfda42ff926a5d5c830509a1e17240b912c12caf3e4d8a3c0d0c30",
    "F5D-cold-1": "8db4e664d41059c29a1a599a562a6c19edf5540dca03e3494316312d493adf44",
}
#: Re-taken at the merge of F5's head c6ea558f (main c7d43871 included) into wp/F4-WO4b (F4-WO6,
#: `docs/F4_DECISIONS.md` "F4-WO6"): `model_version` follows `compiler_sha256` (a061bd49 (F4) /
#: c8dca8b1 (F5) -> 30962450) and the lock's `implementation_sha256` rows of `composed.iapws95-v1`
#: and `cubic.pr-v1`, nothing else: with either side's compiler digest and two rows forced, that
#: side's digests hold. x digests unchanged, F4 unmoved. First in the chain.
MERGE_F4_F5_MOVED: Final = {
    "F1-cold-1": "1df6680dc375002685effdc9f37a4e2e93fe2a754a369487ad09534b3e2f6ab3",
    "F1-replay-1": "1df6680dc375002685effdc9f37a4e2e93fe2a754a369487ad09534b3e2f6ab3",
    "F5D-cold-1": "07788f2d27883aef2fcd0cb1d25d10f58a934d8fa6076ce9beeee8eb08fdab20",
}
#: Re-taken for the merge of X27-WO2 into X27 (`docs/X27_DECISIONS.md` "X27-MRG-PIN"):
#: `model_version` follows `compiler_sha256` (9e2ddf9f and d76c30c6 -> fd2eb9eb), nothing else: with
#: 9e2ddf9f forced every sample keeps X27-WO2's pin, x_sha256 equal on all four. F4 unmoved.
X27_MRG_MOVED: Final = {
    "F1-cold-1": "91e91e96bbe5b3638a7ac29c3274b70a53de7375b4b6763821aee6e59e345110",
    "F1-replay-1": "91e91e96bbe5b3638a7ac29c3274b70a53de7375b4b6763821aee6e59e345110",
    "F5D-cold-1": "642c725531a6eefb8e9cb687765887ab7abb920726b5c507e997dff52e7bfd0f",
}
#: Re-taken for X27-FIX3 (`docs/X27_DECISIONS.md` "X27-FIX3-PIN"): `model_version` follows
#: `compiler_sha256` (fd2eb9eb -> 38e97f7b), nothing else: with fd2eb9eb forced every sample keeps
#: the pin above, x_sha256 equal on all four. F4 unmoved.
X27_FIX3_MOVED: Final = {
    "F1-cold-1": "eeecc17cd8d67bbc952f69576d1b77ef687d85d1c53bbada63e43522992ccc6f",
    "F1-replay-1": "eeecc17cd8d67bbc952f69576d1b77ef687d85d1c53bbada63e43522992ccc6f",
    "F5D-cold-1": "b17a4e1351e069f9c89db75d22c219f40c93c9c2ce71f3df2cba4ae6f503411e",
}
#: Re-taken for X27-WO4 (`docs/X27_DECISIONS.md` "X27-WO4-PIN"): `model_version` follows
#: `compiler_sha256` (38e97f7b -> 195809d9), nothing else: with 38e97f7b forced every sample keeps
#: the pin above, x_sha256 equal on all four. F4 unmoved.
X27_WO4_MOVED: Final = {
    "F1-cold-1": "c16da6548bcf5d8cd547c74a9aad5222a37b199f38f1dcdc4d858daf930f62c0",
    "F1-replay-1": "c16da6548bcf5d8cd547c74a9aad5222a37b199f38f1dcdc4d858daf930f62c0",
    "F5D-cold-1": "d43523603ca00b67fe3fb9e8832487adaf250bc9b4b1411cc7050822526dd530",
}
#: Re-taken for X27-WO5a (`docs/X27_DECISIONS.md` "X27-WO5a-PIN"): `model_version` follows
#: `compiler_sha256` (195809d9 -> 7247c239), nothing else: with 195809d9 forced every sample keeps
#: the pin above, x_sha256 equal on all four. F4 unmoved.
X27_WO5A_MOVED: Final = {
    "F1-cold-1": "add5e197c65009249c946b297ed5d31aed41d87d6c7de37bebfd1d39fac5892a",
    "F1-replay-1": "add5e197c65009249c946b297ed5d31aed41d87d6c7de37bebfd1d39fac5892a",
    "F5D-cold-1": "a4b963c48a45aabe51da53a959774794f18aefc1200ff4a4209bf5bcb611ccfd",
}
#: Each fresh sample's expected certificate digest: the first table holding its key, newest first
#: (both parents' chains of the W3-MM5 merge kept, interleaved by date), else the reference's.
CERTIFICATE_MOVED: Final = (
    X27_WO5A_MOVED,
    X27_WO4_MOVED,
    X27_FIX3_MOVED,
    X27_MRG_MOVED,
    X27_MOVED,
    X27_WO2_MOVED,
    CH08_MOVED,
    TX_MRG_MOVED,
    SCALE_B2_MOVED,
    F7_MRG_MOVED,
    F7_FIX_B_MOVED,
    F7_FIX_A_MOVED,
    F7_WO6E_MOVED,
    F7_WO7A_MOVED,
    F7_WO5_MOVED,
    X13_CLOSE2_MOVED,
    X13_WO10_MOVED,
    X13_WO9_MOVED,
    X13_UNITS3_MOVED,
    X13_UNITS2_MOVED,
    X13_UNITS_MOVED,
    X13_WO3E_MOVED,
    F7_WO2C_MOVED,
    F7_WO4_MOVED,
    F7_WO2A_MOVED,
    F7_WO1_MOVED,
    F6_INTEG3_MOVED,
    F6_SATB_MOVED,
    F6_WO9A_MOVED,
    F6_MM_MOVED,
    F6_WO7D_MOVED,
    F6_WO7C_MOVED,
    F6_WO8_MOVED,
    F6_WO7B2_MOVED,
    F6_WO7B_MOVED,
    F6_WO7S_MOVED,
    MERGE_F4_F5_MOVED,
    MERGE_F5_MAIN_MOVED,
    F5FIX_MOVED,
    F5W5_MOVED,
    MERGE_X17_MOVED,
    F4FIX_MOVED,
    F4WO6A_MOVED,
    F4WO4C_MOVED,
    F6GAP_MOVED,
    CH07_MM_MOVED,
    CH07_M2_MOVED,
    CH07_M1_MOVED,
    PERF_VCM_MOVED,
    MERGE_W3_PRISMA_MOVED,
    PRISMA_CI3_MOVED,
    MERGE_W3_X09_MOVED,
    PRISMA_MM2_MOVED,
    W3_WO2A_MOVED,
    PRISMA_MOVED,
    MERGE_W3_MOVED,
    MERGE_X09_MOVED,
    X10GF_MOVED,
    X10G_MOVED,
    X17_MOVED,
    X09_MOVED,
    STAB1F_MOVED,
    STAB1_MOVED,
    VR_MOVED,
)
#: F1's canonical bundle-certificate digest before VR (wp/PERF 600a4d34, timing-run4-f1replay's one
#: bundle digest on all five replays).
PRE_VR_F1_CANONICAL: Final = "ea1ace6540a52cb9c4c46edcbc225369c319569b683db16e06d725e2f99049fa"
#: The machine class (CPU architecture and OpenBLAS kernel) the reference samples were taken on:
#: TR09 and CI's Haswell-kernel x86-64 runners. The `fresh` samples' digests and the judge's
#: `differing=` row are compared exactly there only: another OpenBLAS kernel moves F4's and F5D's
#: certificate and x digests (DECISION PERF-pins-1: SkylakeX, CI 49675451620 default-install;
#: Sandybridge forced on TR09).
PINNED_ON: Final = "x86_64/Haswell"


def test_the_canonical_certificate_digest_is_the_bundles_bytes(fresh: Path) -> None:
    import hashlib

    samples = reconstruct.load_samples(fresh)
    reference = reconstruct.load_samples(reconstruct.HEAD_SAMPLES)
    assert sorted(samples) == ["F1-cold-1", "F1-replay-1", "F4-cold-1", "F5D-cold-1"]
    here = machine_class()
    moved = []
    for key, sample in samples.items():
        assert run.binding_required(PROTOCOL, sample)
        expected = next(
            (moved[key] for moved in CERTIFICATE_MOVED if key in moved),
            reference[key]["certificate_sha256"],
        )
        x_expected = STAB1_X_MOVED.get(key, reference[key]["x_sha256"])
        if here == PINNED_ON:
            assert sample["certificate_sha256"] == expected
            assert sample["x_sha256"] == x_expected
        elif (sample["certificate_sha256"], sample["x_sha256"]) != (expected, x_expected):
            moved.append(key)
        assert sample["hash_scheme"] == run.HASH_SCHEME
        assert not [f for f in sample["flags"] if f.startswith("certificate_bundle_")]  # load may
        bundle = reconstruct.bundle_of(sample)
        if bundle is None:  # F5D: the direct route writes none
            assert sample["certificate_canonical_sha256"] is not None
            assert sample["bundle_certificate_sha256"] is None
            continue
        held = hashlib.sha256((bundle / reconstruct.CERTIFICATE).read_bytes()).hexdigest()
        assert sample["certificate_canonical_sha256"] == held == sample["bundle_certificate_sha256"]
        # v2: the typed digest of the same document; legacy (PERF-2e-1): the verifier's result,
        # without the plan's two ids the bundle's certificate carries.
        assert sample["certificate_sha256"] != held
    if reconstruct.DEFAULT_PACK.is_dir():
        # The pack was built before VR (see VR_MOVED): it holds the pre-VR F1 bundle certificate.
        packed = reconstruct.DEFAULT_PACK / "head/F1-cold-1/bundle" / reconstruct.CERTIFICATE
        assert hashlib.sha256(packed.read_bytes()).hexdigest() == PRE_VR_F1_CANONICAL
    if here != PINNED_ON:
        pytest.skip(
            f"digests judged on {PINNED_ON} only, this is {here}: certificate or x moved on "
            f"{','.join(moved) or '-'} (DECISION PERF-pins-1)"
        )


#: In a control's edit: the sample's own canonical digest (a bundle digest no mismatch can catch).
CANONICAL: Final = "<canonical>"


def _fresh_copy(tmp_path: Path, fresh: Path, edits: dict[str, dict[str, Any]]) -> Path:
    lines = []
    for line in fresh.read_text("utf-8").splitlines():
        sample = json.loads(line)
        edit = edits.get(f"{sample['fixture']}:{sample['kind']}", {})
        canonical = sample.get("certificate_canonical_sha256")
        lines.append(
            json.dumps(sample | {k: canonical if v == CANONICAL else v for k, v in edit.items()})
        )
    path = tmp_path / "fresh.jsonl"
    path.write_text("\n".join(lines) + "\n", "utf-8")
    return path


def test_a_new_sample_set_meets_the_presence_rules(
    fresh: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Judged with P1's count-run3 (all 31 pairs, exempt): the raw F5D pin drift and VR's
    registered move remain."""
    code, line = _judge([reconstruct.HEAD_SAMPLES, fresh], capsys)
    assert code == 1
    fields = dict(f.split("=", 1) for f in line.split() if "=" in f)
    assert {k: fields[k] for k in ("missing", "unexpected", "presence", "pins", "bundle")} == {
        "missing": "-",
        "unexpected": "-",
        "presence": "-",
        "pins": "F5D:cold",
        "bundle": "-",
    }
    # Off the pinned class an OpenBLAS kernel's moves add pairs to VR's (DECISION PERF-pins-1).
    differing = fields["differing"]
    if machine_class() == PINNED_ON:
        assert differing == VR_DIFFERING
    else:
        assert set(VR_DIFFERING.split(",")) <= set(differing.split(","))
    assert not any(
        run.binding_required(PROTOCOL, s)
        for path in (*reconstruct.P0_SETS, reconstruct.HEAD_SAMPLES)
        for s in reconstruct.load_samples(path).values()
    )


@pytest.mark.parametrize(
    ("edits", "presence", "bundle"),
    [
        ({"F1:cold": {"certificate_canonical_sha256": None}}, "F1:cold", "F1:cold"),
        ({"F1:cold": {"bundle_certificate_sha256": None}}, "F1:cold", "F1:cold"),
        ({"F4:cold": {"certificate_canonical_sha256": None}}, "F4:cold", "F4:cold"),
        ({"F5D:cold": {"bundle_certificate_sha256": CANONICAL}}, "F5D:cold", "-"),
        ({"F5D:cold": {"bundle_certificate_sha256": "1" * 64}}, "F5D:cold", "F5D:cold"),
        ({"F1:cold": {"certificate_canonical_sha256": "0" * 64}}, "-", "F1:cold"),
    ],
    ids=[
        "field_deleted",
        "bundle_deleted",
        "legacy_field_deleted",
        "f5d_bundle_added",
        "f5d_bundle_added_unequal",
        "altered",
    ],
)
def test_each_deletion_control_fails_the_strict_judge(
    tmp_path: Path,
    fresh: Path,
    capsys: pytest.CaptureFixture[str],
    edits: dict[str, dict[str, Any]],
    presence: str,
    bundle: str,
) -> None:
    code, line = _judge([reconstruct.HEAD_SAMPLES, _fresh_copy(tmp_path, fresh, edits)], capsys)
    assert code == 1
    assert f" presence={presence} pins=F5D:cold bundle={bundle}" in line, line


def test_bundle_unbound_names_a_missing_required_side() -> None:
    both = frozenset(run.BOUND)
    digest = {"certificate_canonical_sha256": "a", "bundle_certificate_sha256": "a"}
    assert run.bundle_unbound(digest, both) is None
    assert run.bundle_unbound(digest | {"bundle_certificate_sha256": "b"}, both) == "mismatch"
    assert run.bundle_unbound({"certificate_canonical_sha256": "a"}, both) == "missing_bundle"
    assert run.bundle_unbound({"bundle_certificate_sha256": "a"}, both) == "missing_canonical"
    assert run.bundle_unbound({"certificate_canonical_sha256": "a"}, both - {run.BOUND[1]}) is None
    assert run.bundle_unbound({}, frozenset()) is None  # an exempt or a certificate-less sample
    bound = run.expected_bound(PROTOCOL, {"count"})
    assert bound["F5D:cold"] == frozenset(run.BOUND[:1])
    assert bound["F1:replay"] == bound["F4:cold"] == bound["X2:warm"] == both
    assert bound["X1:cold"] == bound["F6:cold"] == frozenset()


def test_the_exemption_is_by_protocol_digest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    current = run.file_sha256(ROOT / "benchmarks/perf/protocol.json")

    def renamed(sample: dict[str, Any]) -> dict[str, Any]:
        return sample | {"protocol_sha256": current} if sample.get("fixture") == "F3" else sample

    code, line = _judge([_edited(tmp_path, "s.jsonl", renamed)], capsys)
    assert code == 1 and "presence=F3:c1,F3:c2,F3:cold,F3:warm " in line
    assert "bundle=F3:c1,F3:c2,F3:cold,F3:warm" in line


def test_the_exemption_transition_at_perf_2f_is_pinned() -> None:
    """Codex PERF-2f-RES: the last presence amendment in protocol order governs. Per protocol
    digest, exempt (False) or required (True) under PERF-2e-2 alone and under PERF-2f: only the
    unused intermediate PERF-2e-1 protocol (abc5526b) flips to required."""
    current = run.file_sha256(ROOT / "benchmarks/perf/protocol.json")
    before_2f = PROTOCOL | {
        "amendments": [a for a in PROTOCOL["amendments"] if a.get("decision") != "PERF-2f"]
    }
    old = next(a for a in PROTOCOL["amendments"] if a.get("decision") == "PERF-2e-2")
    smoke = "318b90f90781c4264ded694a57593358438a2949333c0645e517ff82cb19a54d"  # PERF-2e's smokes
    table = {d: (False, False) for d in old["exempt_protocol_sha256"]}
    (flip,) = [d for d in table if d.startswith("abc5526b")]
    table |= {flip: (False, True), smoke: (True, True), current: (True, True)}
    assert len(table) == 7
    for digest, want in table.items():
        sample = {"protocol_sha256": digest}
        got = (run.binding_required(before_2f, sample), run.binding_required(PROTOCOL, sample))
        assert got == want, digest[:12]


def test_strict_identity_fails_a_sample_unbound_from_its_bundle(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def edit(sample: dict[str, Any]) -> dict[str, Any]:
        if (sample.get("fixture"), sample.get("kind")) == ("F2", "c1"):
            return sample | {
                "certificate_canonical_sha256": "0" * 64,
                "bundle_certificate_sha256": "1" * 64,
            }
        return sample

    code, line = _judge([_edited(tmp_path, "s.jsonl", edit)], capsys)
    assert code == 1 and line.endswith(" bundle=F2:c1 canonical=-")
    code, line = _judge([reconstruct.P0_SAMPLES], capsys)
    assert code == 0 and line.endswith(" bundle=- canonical=-")


def _canonical_copies(tmp_path: Path, row: str, digests: tuple[str, str], bundle: bool) -> Path:
    """Two copies of the P0 sample of `row` (`<fixture>:cold`) under the current protocol, P0
    fields unchanged, the bound digests added (codex PERF-2e-RES: both = 'a' * 64, 'b' * 64)."""
    fixture, kind = row.split(":")
    current = run.file_sha256(ROOT / "benchmarks/perf/protocol.json")
    base = next(
        json.loads(line)
        for path in reconstruct.P0_SETS
        for line in path.read_text("utf-8").splitlines()
        if (json.loads(line).get("fixture"), json.loads(line).get("kind")) == (fixture, kind)
        and json.loads(line).get("outcome") not in (None, "child_error")
    )
    copies = []
    for digest in digests:
        extra = {"certificate_canonical_sha256": digest * 64, "protocol_sha256": current}
        if bundle:
            extra["bundle_certificate_sha256"] = digest * 64
        copies.append(json.dumps(base | extra))
    path = tmp_path / f"{fixture}.jsonl"
    path.write_text("\n".join(copies) + "\n", "utf-8")
    return path


@pytest.mark.parametrize(("row", "bundle"), [("F4:cold", True), ("F5D:cold", False)])
def test_a_changed_final_document_across_runs_fails_the_judge(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], row: str, bundle: bool
) -> None:
    path = _canonical_copies(tmp_path, row, ("a", "b"), bundle)
    code, line = _judge([*reconstruct.P0_SETS, path], capsys)
    assert code == 1
    assert f"canonical={row}[{'a' * 64}|{'b' * 64}]" in line
    assert "differing=- " in line and "presence=- " in line and "bundle=- " in line


@pytest.mark.parametrize(("row", "bundle"), [("F4:cold", True), ("F5D:cold", False)])
def test_an_unchanged_final_document_across_runs_passes_the_judge(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], row: str, bundle: bool
) -> None:
    path = _canonical_copies(tmp_path, row, ("a", "a"), bundle)
    code, line = _judge([*reconstruct.P0_SETS, path], capsys)
    assert code == 0, line
    assert line.endswith(" canonical=-")
