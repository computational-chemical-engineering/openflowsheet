"""CMP-R12, part C: what the two tool scripts share (`cmp_r12_idaes.py`, `cmp_r12_tespy.py`).

Authority: `docs/derivations/CMP-R12-registration.md`, sections 5 to 7. It runs in the environment
of a tool: standard library only, and nothing of this project's package. It reads the case files
that hold no expectation of a registered state, fingerprints the environment, judges the probes
against the closed forms in the probe file, and writes one record per case or control. It computes
no difference for a registered state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "benchmarks" / "cmp" / "r12_inputs.json"
PROBES = ROOT / "benchmarks" / "cmp" / "r12_probes.json"
OUT = ROOT / "evidence" / "CMP-R12" / "tool"
#: CMP.A3: a probe is at most this many tolerances from its closed form.
PROBE_LIMIT = 0.1

#: A solve of one case: (case, its settings, control or None, the case file) -> the run's record.
Solve = Callable[[dict[str, Any], dict[str, Any], str | None, dict[str, Any]], dict[str, Any]]


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pip_freeze_sha256() -> str:
    """As `scripts/build-reference-envs.sh` prints it: the sorted output of `pip freeze`."""
    out = subprocess.run(
        [sys.executable, "-m", "pip", "freeze"], check=True, capture_output=True
    ).stdout
    return hashlib.sha256(b"".join(sorted(out.splitlines(keepends=True)))).hexdigest()


def tree_hash(root: Path) -> str:
    """The build script's `tree_hash`: one hash over the sorted per-file hashes."""
    names = sorted(
        "./" + path.relative_to(root).as_posix()
        for folder, _, files in os.walk(root)
        for path in (Path(folder) / name for name in files)
        if path.is_file() and not path.is_symlink()
    )
    listing = "".join(f"{file_sha256(root / name[2:])}  {name}\n" for name in names)
    return hashlib.sha256(listing.encode()).hexdigest()


def finite(x: Any) -> Any:
    """JSON-safe: a number that is not finite becomes its name, recursively."""
    if isinstance(x, float) and not math.isfinite(x):
        return repr(x)
    if isinstance(x, dict):
        return {str(k): finite(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [finite(v) for v in x]
    return x


def write(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(finite(record), indent=1) + "\n", encoding="utf-8")


def settings_of(document: dict[str, Any], case: dict[str, Any], tool: str) -> dict[str, Any]:
    """The registered settings A and B of the tool for the row of the case."""
    settings = document["settings"][tool]
    return dict(settings[case["row"]] if case["row"] in settings else settings)


def record_of(
    solve: Solve,
    case: dict[str, Any],
    control: str | None,
    document: dict[str, Any],
    about: dict[str, Any],
) -> dict[str, Any]:
    """One case or control at both settings."""
    runs = {
        label: {"setting": setting, **solve(case, setting, control, document)}
        for label, setting in settings_of(document, case, about["tool"]).items()
    }
    return {**about, "control": control, "kind": case["kind"], "row": case["row"], "runs": runs}


def distance(run: dict[str, Any], case: dict[str, Any], expected: dict[str, str]) -> float:
    """Largest distance to a probe's closed form, in tolerances; infinite without a solution."""
    if not run["converged"]:
        return math.inf
    off = [
        abs(run["quantities"][k] - float(x)) / float(case["tolerance"][k])
        for k, x in expected.items()
    ]
    return math.inf if any(math.isnan(x) for x in off) else max(off)


def probes(
    solve: Solve,
    controls: Callable[[dict[str, Any]], str | None],
    kinds: tuple[str, ...],
    document: dict[str, Any],
    about: dict[str, Any],
) -> bool:
    """CMP.A3: solve the probes of the tool's kinds first; true if all are within the limit."""
    cases = json.loads(PROBES.read_text(encoding="utf-8"))["probes"]
    found: dict[str, Any] = {}
    good = True
    for name, case in cases.items():
        if case["kind"] not in kinds:
            continue
        planted = controls(case) if case["control"] else None
        todo = [(name, None, case["expected"])]
        todo += [(f"{planted}-{name}", planted, case["control"])] if planted else []
        for key, control, expected in todo:
            record = record_of(solve, case, control, document, {**about, "case": name})
            for label, run in record["runs"].items():
                off = distance(run, case, expected)
                run["distance_in_tolerances"] = off
                good = good and off <= PROBE_LIMIT
                print(f"probe {key} {label}: converged {run['converged']}, {off:.3g} tau")
            found[key] = record
    what = "states that are not registered, solved before the registered ones (CMP.A3)"
    target = OUT / about["tool"].lower() / "probes.json"
    write(target, {"what": what, "limit_in_tolerances": PROBE_LIMIT, "probes": found})
    return good


def main(
    solve: Solve,
    controls: Callable[[dict[str, Any]], str | None],
    probe_controls: Callable[[dict[str, Any]], str | None],
    kinds: tuple[str, ...],
    about: dict[str, Any],
) -> int:
    """Probes first, then every registered case and its control of the tool's kinds."""
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", type=Path, nargs="?", default=CASES, help="the case file")
    parser.add_argument("--probes", action="store_true", help="stop after the probes")
    arguments = parser.parse_args()
    document = json.loads(arguments.cases.read_text(encoding="utf-8"))
    about = {**about, "case_file_sha256": file_sha256(arguments.cases)}
    if not probes(solve, probe_controls, kinds, document, about):
        print("a probe is off: no registered state is solved", file=sys.stderr)
        return 1
    if arguments.probes:
        return 0
    for name, case in document["cases"].items():
        if case["kind"] not in kinds:
            continue
        for control in dict.fromkeys((None, controls(case))):
            key = f"{control}-{name}" if control else name
            record = record_of(solve, case, control, document, {**about, "case": name})
            write(OUT / about["tool"].lower() / f"{key}.json", record)
            print(key, {k: run["converged"] for k, run in record["runs"].items()}, flush=True)
    return 0
