"""RR1 diagnosis step 1: solve F5 (benchmarks/x08/changeset.json, default policy) in this process
and record every `multiphase._rachford_rice` call's operands, its result and its pass count.

    python record.py <out.pkl>

Prints one SUMMARY line: calls, capped, passes, wall, outcome.
"""

from __future__ import annotations

import contextlib
import io
import json
import pickle
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from openflowsheet.application.cli import main
from openflowsheet.phase import multiphase, rachford_rice

ROOT = Path.cwd()
calls: list[dict] = []
original_rr = multiphase._rachford_rice
original_dir = rachford_rice._rr_direction
passes = [0]


def counted_direction(*args, **kwargs):
    passes[0] += 1
    return original_dir(*args, **kwargs)


def recorded_rr(ln_phi, z):
    passes[0] = 0
    beta = original_rr(ln_phi, z)
    calls.append(
        {
            "ln_phi": np.array(ln_phi, copy=True),
            "z": np.array(z, copy=True),
            "beta": np.array(beta, copy=True),
            "passes": passes[0],
        }
    )
    return beta


def cli(*argv: str):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def run() -> None:
    multiphase._rachford_rice = recorded_rr
    rachford_rice._rr_direction = counted_direction
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        code, _ = cli("project", "init", str(project), "--project-id", "rr1")
        assert code == 0
        code, committed = cli(
            "api",
            "commit_change",
            "--project",
            str(project),
            "--json-file",
            str(ROOT / "benchmarks/x08/changeset.json"),
        )
        assert code == 0, committed
        request = Path(tmp) / "solve.json"
        request.write_text(
            json.dumps({"revision_id": committed["revision_id"], "policy_id": "default"})
        )
        started = time.perf_counter()
        code, solved = cli("api", "solve", "--project", str(project), "--json-file", str(request))
        wall = time.perf_counter() - started
        job = project / "jobs" / solved["job_id"] / "bundle" / "artifacts"
        state = json.loads((job / "solution-state.json").read_text())
        certificate = json.loads((job / "solution-certificate.json").read_text())
    capped = sum(1 for c in calls if c["passes"] >= 500)
    total = sum(c["passes"] for c in calls)
    hist = {}
    for c in calls:
        b = "<=10" if c["passes"] <= 10 else ("500" if c["passes"] >= 500 else "11-499")
        hist[b] = hist.get(b, 0) + 1
    with open(sys.argv[1], "wb") as f:
        pickle.dump(
            {
                "calls": calls,
                "solved": solved,
                "state": state,
                "certificate": certificate,
                "wall": wall,
            },
            f,
        )
    status = {k: solved.get(k) for k in ("status", "outcome", "verification") if k in solved}
    cert = certificate.get("status") or certificate.get("verdict")
    print(
        f"SUMMARY rr1-record calls={len(calls)} capped={capped} passes={total} hist={hist} "
        f"wall={wall:.1f} solved={status} cert={cert}"
    )


if __name__ == "__main__":
    run()
