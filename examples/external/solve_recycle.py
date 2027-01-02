"""Solves a recycle around the external reactor `shift_reactor` (see README.md beside this file).

python solve_recycle.py <new project folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch

HERE = Path(__file__).resolve().parent


def main(project: str) -> None:
    records = (HERE.parent / "reactor-records.json").read_text("utf-8")
    change = json.loads((HERE / "shift-recycle.changeset.json").read_text("utf-8"))
    LocalApplication.create(project).close()
    with LocalApplication.open(project) as app:
        file = {"format": "record-v2-json", "content": records}
        registered = dispatch(app, "register_record", {"file": file})["results"]
        names = [record["id"] for record in json.loads(records)]
        digests = {n: r["record_sha256"] for n, r in zip(names, registered, strict=True)}
        for edit in change["edits"]:
            if edit["path"] == ["component_set"]:
                for component in edit["value"]["components"]:
                    component["record"] = digests[component["id"]]
        dispatch(app, "commit_change", change)
        run = app.solve(change["new_revision_id"], "default")
        state = json.loads(app.artifact_bytes(f"{run.job_id}:bundle/solution-state.json"))
    print(run.outcome, run.verification_status)
    values = state["variables"]
    for stream in ("S", "RET", "PER"):
        flow = values[f"{stream}@fluid~n[H2]"]
        print(f"H2 in {stream}: {flow:.4f} mol/s")
    print(f"T at the outlets: {values['R~x[t_out_retentate]']:.2f} K")
    print(f"heat into the reactor: {values['R~Q[duty]']:.0f} W")


if __name__ == "__main__":
    main(sys.argv[1])
