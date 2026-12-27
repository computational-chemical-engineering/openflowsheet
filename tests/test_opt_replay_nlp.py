"""OPT WO-6 gate G13 (design §4.9, §6; §9.5's OPT-A3 extension), the audited half: an optimisation
record replays to `MATCH`, and the controls fail as they must.

- OPT-A2's record (3 starts, all verified) and OPT-A3's (V1 on the phase-boundary form, B
  recomputed): `replay_optimization(rerun=True)` → `MATCH`, no difference, every bundle re-run.
- One byte of a start's `candidate-revision.json` changed → integrity failure (`tampered`), not
  re-run (`NOT_RUN`).
- A verification float (V6's objective) moved beyond the registered comparison policy, with the
  manifest's hash re-made so that integrity passes → `MISMATCH` naming that member; on OPT-A3 the
  boundary form's rcond₁ likewise.
- OPT-A3's record written under one OpenBLAS kernel replays to `MATCH` in a process with another,
  both ways (X07b ruling 1, R11-4; ADR 0025 Amendment 1).
- Without `rerun`: `inspected_archived_results`, `NOT_RUN`.

The committed fixture that the default environment (and the aarch64 CI leg) replays without Ipopt
is `tests/fixtures/opt/replay/OPT-A2`, written by `OPT_WRITE_REPLAY_FIXTURE=<dir>` on this test
(`tests/test_opt_replay.py` replays it).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from m03_fixture_compare import Machine

from openflowsheet.application.revision_routes import REVISION_ROUTES
from openflowsheet.canonical import canonical_json
from openflowsheet.orchestrator.policies import DEFAULT_POLICY_ID, resolve_policy
from openflowsheet.studies.nlp.replay import MANIFEST, replay_optimization
from openflowsheet.studies.nlp.revision import OptimizationOutcome, optimize_revision
from openflowsheet.verify.verdict import CheckPolicy

pytestmark = pytest.mark.nlp

OPT = Path(__file__).resolve().parents[1] / "benchmarks" / "opt"
EXPECTED = json.loads((OPT / "expected.json").read_bytes())
POLICY = resolve_policy(DEFAULT_POLICY_ID, "revision_eo")
assert POLICY is not None


@pytest.fixture(scope="module")
def records(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("opt-replay")


@cache
def _run(case: str, directory: Path) -> OptimizationOutcome:
    flowsheet = EXPECTED["flowsheets"][case]
    document = json.loads((OPT / "flowsheets" / f"{flowsheet}.json").read_bytes())
    request = json.loads((OPT / "requests" / f"{case}.json").read_bytes())
    return optimize_revision(
        document,
        request,
        directory=directory / case,
        solve_policy=POLICY,
        check_policy=CheckPolicy(),
        routes=REVISION_ROUTES,
    )


def _copy(case: str, records: Path, name: str) -> Path:
    outcome = _run(case, records)
    assert outcome.record_dir is not None
    target = records / f"{case}-{name}"
    shutil.copytree(outcome.record_dir, target)
    return target


def _rehash(record: Path, relative: str) -> None:
    """Re-make `relative`'s hash in the manifest, so that integrity passes over an edit."""
    manifest = json.loads((record / MANIFEST).read_bytes())
    payload = (record / relative).read_bytes()
    manifest["members"][relative] = hashlib.sha256(payload).hexdigest()
    (record / MANIFEST).write_bytes(canonical_json(manifest))


@pytest.mark.parametrize("case", ["OPT-A2", "OPT-A3"])
def test_g13_a_record_replays_to_match(case: str, records: Path, tmp_path: Path) -> None:
    record = _copy(case, records, "match")
    report = replay_optimization(
        record, rerun=True, rerun_directory=tmp_path / "rerun", routes=REVISION_ROUTES
    )
    assert report.integrity.ok
    assert report.differences == (), report.differences
    assert (report.mode, report.verdict) in {
        ("exact_replay", "MATCH"),
        ("compatible_reproduction", "MATCH"),
    }, report.as_document()
    inspected = replay_optimization(
        record, rerun=False, rerun_directory=tmp_path / "unused", routes=REVISION_ROUTES
    )
    assert (inspected.mode, inspected.verdict) == ("inspected_archived_results", "NOT_RUN")
    target = os.environ.get("OPT_WRITE_REPLAY_FIXTURE")
    if target and case == "OPT-A2":
        destination = Path(target) / case
        shutil.rmtree(destination, ignore_errors=True)
        shutil.copytree(record, destination)


def test_g13_one_tampered_byte_is_an_integrity_failure(records: Path, tmp_path: Path) -> None:
    record = _copy("OPT-A2", records, "tampered")
    member = record / "starts" / "0" / "candidate-revision.json"
    payload = bytearray(member.read_bytes())
    payload[len(payload) // 2] ^= 0x01
    member.write_bytes(bytes(payload))
    report = replay_optimization(
        record, rerun=True, rerun_directory=tmp_path / "rerun", routes=REVISION_ROUTES
    )
    assert not report.integrity.ok
    assert report.integrity.tampered == ("starts/0/candidate-revision.json",)
    assert (report.mode, report.verdict) == ("inspected_archived_results", "NOT_RUN")


def _edit(record: Path, relative: str, edit: Any) -> None:
    document = json.loads((record / relative).read_bytes())
    edit(document)
    (record / relative).write_bytes(canonical_json(document))
    _rehash(record, relative)


def test_g13_an_edited_verification_float_is_a_mismatch(records: Path, tmp_path: Path) -> None:
    record = _copy("OPT-A2", records, "edited")
    relative = "starts/1/verification.json"

    def moved(document: dict[str, Any]) -> None:
        document["objective"] = document["objective"] * (1 + 1e-6)

    _edit(record, relative, moved)
    report = replay_optimization(
        record, rerun=True, rerun_directory=tmp_path / "rerun", routes=REVISION_ROUTES
    )
    assert report.integrity.ok
    assert report.verdict == "MISMATCH"
    assert [d for d in report.differences if d.startswith(relative)], report.differences


def test_g13_opt_a3_an_edited_boundary_rcond_is_a_mismatch(records: Path, tmp_path: Path) -> None:
    """§9.5: the boundary form's rcond₁ (V1's detail) moved beyond the policy → `MISMATCH`."""
    record = _copy("OPT-A3", records, "rcond")
    relative = "starts/0/verification.json"
    found: list[str] = []

    def moved(node: Any, path: str = "") -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if "rcond" in key and isinstance(value, float):
                    node[key] = value * 1.5
                    found.append(f"{path}/{key}")
                else:
                    moved(value, f"{path}/{key}")
        elif isinstance(node, list):
            for index, item in enumerate(node):
                moved(item, f"{path}/{index}")

    _edit(record, relative, moved)
    assert found, "OPT-A3's verification records no rcond"
    report = replay_optimization(
        record, rerun=True, rerun_directory=tmp_path / "rerun", routes=REVISION_ROUTES
    )
    assert report.integrity.ok
    assert report.verdict == "MISMATCH"
    assert [d for d in report.differences if d.startswith(relative)], report.differences


#: Two OpenBLAS kernels per architecture, for `OPENBLAS_CORETYPE`: one is not this process's.
X86_64_KERNELS = ("Sandybridge", "Haswell")
ARM64_KERNELS = ("ARMV8", "NEOVERSEN1")
X86_64 = platform.machine().lower() in {"x86_64", "amd64"}


def other_kernel_child(record: str, directory: str) -> None:
    """In a process of its own: write OPT-A3's record under this kernel, replay the caller's."""
    written = _run("OPT-A3", Path(directory)).record_dir
    report = replay_optimization(
        Path(record), rerun=True, rerun_directory=Path(directory) / "rerun", routes=REVISION_ROUTES
    )
    answer = {
        "kernels": sorted({str(kernel) for kernel in Machine.this().kernels.values()}),
        "record": str(written),
        "verdict": report.verdict,
        "differences": list(report.differences),
    }
    Path(directory, "answer.json").write_text(json.dumps(answer), encoding="utf-8")


def test_r11_4_opt_a3_replays_to_match_under_another_kernel(records: Path, tmp_path: Path) -> None:
    record = _copy("OPT-A3", records, "other-kernel")
    own = {str(kernel) for kernel in Machine.this().kernels.values()}
    other = next(name for name in (X86_64_KERNELS if X86_64 else ARM64_KERNELS) if name not in own)
    directory = tmp_path / "child"
    directory.mkdir()
    code = "import sys, test_opt_replay_nlp as t; t.other_kernel_child(*sys.argv[1:])"
    search = os.pathsep.join((str(Path(__file__).parent), os.environ.get("PYTHONPATH", "")))
    child = subprocess.run(
        [sys.executable, "-c", code, str(record), str(directory)],
        env={**os.environ, "OPENBLAS_CORETYPE": other, "PYTHONPATH": search},
        capture_output=True,
        text=True,
        check=False,
    )
    assert child.returncode == 0, child.stderr
    answer = json.loads((directory / "answer.json").read_text(encoding="utf-8"))
    if X86_64:  # elsewhere the build may hold one kernel only, and the replay is then a plain one
        assert answer["kernels"] == [other], (answer["kernels"], own)
    assert (answer["verdict"], answer["differences"]) == ("MATCH", [])
    report = replay_optimization(
        Path(answer["record"]),
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        routes=REVISION_ROUTES,
    )
    assert (report.verdict, report.differences) == ("MATCH", ()), report.differences
