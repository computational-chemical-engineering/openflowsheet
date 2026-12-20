# ruff: noqa: E501  (RR1b proof tool, not product code)
"""RR1b proof tool (not product code): solve one benchmark changeset (default policy) in this
process and record every `multiphase._rachford_rice` call (operands, result or refusal reason,
pass count), every `multiphase._substitution` (slots in, slots out, its removal records), every
`_closure_within_tau_beta` (None or its record) and every `flash_face` reached through
`phase.flash` (signature and T, or the error).
    python record_b.py <changeset.json> <out.pkl>
Runs against whichever `openflowsheet` is first on PYTHONPATH (so the same tool records the
tree before and after the rule). Prints one SUMMARY line.
"""

from __future__ import annotations

import contextlib
import importlib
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

flash = importlib.import_module(
    "openflowsheet.phase.flash"
)  # the package exports a `flash` function

calls: list[dict] = []
substitutions: list[dict] = []
closures: list[dict] = []
flashes: list[dict] = []
original_rr = multiphase._rachford_rice
original_dir = rachford_rice._rr_direction
original_sub = multiphase._substitution
original_flash = flash.flash_face
passes = [0]


def counted_direction(*args, **kwargs):
    passes[0] += 1
    return original_dir(*args, **kwargs)


def recorded_rr(ln_phi, z):
    passes[0] = 0
    call = {"ln_phi": np.array(ln_phi, copy=True), "z": np.array(z, copy=True)}
    try:
        beta = original_rr(ln_phi, z)
    except Exception as error:  # the refusal, recorded and passed on
        calls.append({**call, "beta": None, "passes": passes[0], "refused": repr(error)})
        raise
    calls.append({**call, "beta": np.array(beta, copy=True), "passes": passes[0], "refused": None})
    return beta


def recorded_sub(face, slots, z, pressure, t, records):
    before = len(records)
    event = {"in": [s.phase.render() for s in slots], "t": t}
    try:
        kept = original_sub(face, slots, z, pressure, t, records)
    except Exception as error:
        substitutions.append(
            {**event, "out": None, "records": records[before:], "error": repr(error)}
        )
        raise
    substitutions.append(
        {
            **event,
            "out": [s.phase.render() for s in kept],
            "records": records[before:],
            "error": None,
        }
    )
    return kept


original_closure = multiphase._closure_within_tau_beta


def recorded_closure(face, slots, z, t, p, report, point):
    found = original_closure(face, slots, z, t, p, report, point)
    closures.append(
        {
            "slots": [s.phase.render() for s in slots],
            "t": t,
            "record": None if found is None else found[1],
        }
    )
    return found


def recorded_flash(face, n, form, *args, **kwargs):
    try:
        found = original_flash(face, n, form, *args, **kwargs)
    except Exception as error:
        flashes.append({"form": form, "n": tuple(n), "out": None, "t": None, "error": repr(error)})
        raise
    flashes.append(
        {
            "form": form,
            "n": tuple(n),
            "out": [s.phase.render() for s in found.slots],
            "t": found.temperature,
            "error": None,
        }
    )
    return found


def cli(*argv: str):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def run() -> None:
    changeset = Path(sys.argv[1]).resolve()
    multiphase._rachford_rice = recorded_rr
    rachford_rice._rr_direction = counted_direction
    multiphase._substitution = recorded_sub
    multiphase._closure_within_tau_beta = recorded_closure
    flash.flash_face = recorded_flash
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        code, _ = cli("project", "init", str(project), "--project-id", "rr1b")
        assert code == 0
        code, committed = cli(
            "api", "commit_change", "--project", str(project), "--json-file", str(changeset)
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
    refused = sum(1 for c in calls if c["refused"])
    removals = sum(len(s["records"]) for s in substitutions)
    with open(sys.argv[2], "wb") as f:
        pickle.dump(
            {
                "calls": calls,
                "substitutions": substitutions,
                "closures": closures,
                "flashes": flashes,
                "solved": solved,
                "state": state,
                "certificate": certificate,
                "wall": wall,
            },
            f,
        )
    print(
        f"SUMMARY rr1b-record calls={len(calls)} capped={capped} refused={refused} "
        f"passes={sum(c['passes'] for c in calls)} ss={len(substitutions)} ss_removals={removals} "
        f"closures={len(closures)} converted={sum(1 for c in closures if c['record'])} "
        f"flashes={len(flashes)} wall={wall:.1f} outcome={solved.get('outcome')} "
        f"verification={solved.get('verification_status')}"
    )


if __name__ == "__main__":
    run()
