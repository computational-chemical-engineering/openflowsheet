"""LINE07 PERF-2b: regenerate the exact certificate preimages at a pinned SHA (codex PERF-2-RES 1).

    cd <detached worktree at SHA> && PYTHONPATH=src python <perf>/benchmarks/perf/regenerate.py \
        --samples <set>/samples.jsonl --out DIR KEY ...

A sample's `certificate_sha256` hashes `json.dumps(certificate.as_document(), sort_keys=True,
default=str)` in the run's process (`run.py`). The bundle's `solution-certificate.json` is the
canonical JSON of the same document (ADR 0002: `1.0` is written `1`, `-0.0` is written `0`), so
it is not that digest's preimage: the preimage is missing and is regenerated here, by the route's
own call (`run_v2_compiled(revision, store, policy, check_policy)`, as `revision_run` and the
replay make it) on the bundle's recorded inputs and a copy of its project's record stack, or by
F5D's direct route (`run.py` `child_direct`). The checkout's `openflowsheet` must be the one
imported (asserted). Per key it writes `<key>.json`: the exact certificate text, its digest, `x`'s
digest, the data lock, the structure document v2, the unit declarations, `model_version` and
`cubic.pr-v1`'s `descriptor_sha256` at that SHA. A key is `<fixture>-<kind>-<index>`; keys with
the same inputs share one solve. Nothing is compared here: `reconstruct.py` judges.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

METHOD = ("property_method", "cubic.pr-v1", "1.0.0")


def _sample_inputs(sample: Mapping[str, Any]) -> tuple[Path, Path]:
    """(project, bundle) whose recorded inputs the sample's run solved; a replay's rerun solves
    its cold job's bundle."""
    spec = json.loads(Path(sample["log"]).with_suffix(".spec.json").read_text("utf-8"))
    project = Path(spec["project"])
    job = spec["job_id"] if sample["kind"] == "replay" else sample["job_id"]
    return project, project / "jobs" / str(job) / "bundle"


def _dump(found: Any, started: float) -> dict[str, Any]:
    import numpy as np

    from openflowsheet.registry import default_registry

    text = json.dumps(found.certificate.as_document(), sort_keys=True, default=str)
    compiled = found.problem.compiled
    return {
        "root_git": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip(),
        "x_sha256": hashlib.sha256(
            np.asarray(found.result.x, dtype=np.float64).tobytes()
        ).hexdigest(),
        "certificate_text": text,
        "certificate_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "data_lock": json.loads(json.dumps(dict(found.data_lock))),
        "data_lock_sha256": found.data_lock_sha256,
        "structure": json.loads(json.dumps(dict(compiled.structure))),
        "declarations": [d.as_document() for d in compiled.declarations],
        "model_version": compiled.model_version,
        "descriptor_sha256": default_registry().resolve(*METHOD).descriptor_sha256,
        "outcome": str(found.result.outcome),
        "wall_s": round(time.monotonic() - started, 1),
    }


def _bundle_run(project: Path, bundle: Path) -> dict[str, Any]:
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.numerics.solve_record import SolvePolicy
    from openflowsheet.verify.verdict import CheckPolicy

    artifacts = bundle / "artifacts"
    revision = json.loads((artifacts / "revision.json").read_text("utf-8"))
    policy = SolvePolicy.from_document(json.loads((artifacts / "solve-policy.json").read_text()))
    check = json.loads((artifacts / "check-policy.json").read_text("utf-8"))
    check_policy = CheckPolicy(policy_id=check["policy_id"], tolerances=check["tolerances"])
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "project"
        shutil.copytree(project, copy)
        with LocalApplication.open(copy) as app:
            started = time.monotonic()
            found = run_v2_compiled(revision, app._core.records, policy, check_policy)
            return _dump(found, started)


def _direct_run(checkout: Path) -> dict[str, Any]:
    """F5D: `run.py` `child_direct`'s route at the checkout."""
    for part in ("tests/f6", "tests", "scripts"):
        sys.path.insert(0, str(checkout / part))
    here = Path.cwd()
    os.chdir(checkout / "tests/f6")
    from test_record_admission import _projections, case_revision  # type: ignore[import-not-found]
    from test_route_c3 import RUN_POLICY  # type: ignore[import-not-found]

    from openflowsheet.application import v2_compiled_run as vr
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch

    document = case_revision()
    with LocalApplication.in_memory() as app:
        records = {"format": "record-v2-json", "content": json.dumps(_projections())}
        dispatch(app, "register_record", {"file": records})
        started = time.monotonic()
        found = vr.run_v2_compiled(document, app._core.records, RUN_POLICY)
    os.chdir(here)
    return _dump(found, started)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LINE07 PERF-2b preimage regeneration")
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("keys", nargs="+")
    arguments = parser.parse_args(argv)
    checkout = Path.cwd().resolve()
    import openflowsheet

    assert Path(openflowsheet.__file__).resolve().is_relative_to(checkout), openflowsheet.__file__
    samples = {}
    for line in arguments.samples.read_text("utf-8").splitlines():
        sample = json.loads(line)
        if "kind" in sample:
            samples[f"{sample['fixture']}-{sample['kind']}-{sample['index']}"] = sample
    arguments.out.mkdir(parents=True, exist_ok=True)
    done: dict[str, dict[str, Any]] = {}
    for key in arguments.keys:
        sample = samples[key]
        if sample["fixture"] == "F5D":
            identity = "F5D"
        else:
            project, bundle = _sample_inputs(sample)
            identity = hashlib.sha256(
                b"".join(
                    (bundle / "artifacts" / name).read_bytes()
                    for name in ("revision.json", "solve-policy.json", "check-policy.json")
                )
                + str(project).encode()
            ).hexdigest()
        if identity not in done:
            done[identity] = (
                _direct_run(checkout) if identity == "F5D" else _bundle_run(project, bundle)
            )
        found = done[identity]
        (arguments.out / f"{key}.json").write_text(json.dumps(found, sort_keys=True), "utf-8")
        print(
            f"{key} git={found['root_git'][:12]} x={found['x_sha256'][:12]} "
            f"cert={found['certificate_sha256'][:12]} sample={sample['certificate_sha256'][:12]} "
            f"{found['outcome']} wall={found['wall_s']}",
            flush=True,
        )
    print("EXIT 0", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
