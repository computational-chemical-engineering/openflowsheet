"""Support for the tests of the session with an external model (X27-WO4): packages in a temporary
directory, their interface, and a model that misbehaves on request. Not collected."""

from __future__ import annotations

import importlib
import json
import shutil
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import numpy as np

from openflowsheet.adapters.external.session import ExternalSession
from openflowsheet.adapters.external.unit_messages import Opening
from openflowsheet.adapters.external.unit_program import ExternalProgram
from openflowsheet.registry.external import read_description
from openflowsheet.units.formula import formula_counts
from openflowsheet.units_v2.external_block import (
    Conserved,
    ExternalInterface,
    ExternalPort,
    Movable,
    Range,
)

ROOT: Final = Path(__file__).resolve().parents[2]
EXAMPLES: Final = ROOT / "examples" / "external"
SHIFT: Final = EXAMPLES / "shift_reactor"
TEMPLATE: Final = EXAMPLES / "template"
#: u of the shift reactor: the prototype's feed, T, P and volume.
FEED: Final = (1.0, 3.0, 0.05, 0.05, 0.02, 1e-6)
STATE: Final = (*FEED, 620.0, 20e5, 1.0)

#: The shift reactor behind a loop of its own that commits one fault, named by its argument.
FAULTY: Final = '''
import json, os, signal, subprocess, sys, time
import ofs_unit, model

fault = sys.argv[1]
session = ofs_unit.Session(model.ShiftReactor)


def send(text):
    sys.stdout.write(text)
    sys.stdout.flush()


def hang():
    while True:
        time.sleep(0.05)


def before(kind, answer):
    """Faults in place of an answer."""
    if fault == f"hang_{kind}":
        hang()
    if fault == "slow" and kind in ("hello", "open"):
        time.sleep(2.0)
    if fault == f"exit_{kind}":
        sys.stderr.write("first line\\nno licence\\x1b[31m for this model\\n")
        sys.stderr.flush()
        os._exit(3)
    if fault == f"abort_{kind}":
        os.abort()
    if fault == f"text_{kind}":
        send("iteration 1: residual 0.5\\n")
    if fault == f"half_{kind}":
        send(json.dumps(answer)[:10])
        os._exit(0)


def child_of_child():
    """Dies and leaves a process behind that holds its standard output."""
    left = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    with open("left.pid", "w") as stream:
        stream.write(str(left.pid))
    os._exit(4)


def altered(answer):
    y = answer["y"]
    if fault == "nan":
        y[0] = float("nan")
    elif fault == "infinity":
        y[0] = "INF"
    elif fault == "flag":
        y[0] = True
    elif fault == "null_flow":
        y[0] = None
    elif fault == "short":
        del y[-1]
    elif fault == "negative":
        y[0] = -0.01
    elif fault == "defect":
        y[0] += 1.05e-8  # ten times the declared 1e-9 of the 1.05 mol/s of carbon
    elif fault == "other_id":
        answer["id"] += 1
    elif fault == "member":
        answer["report"] = {}
    elif fault == "report":
        answer["reports"] = {"peak": 1.0}
    elif fault == "child_of_child":
        child_of_child()
    return answer


if fault == "deaf" and hasattr(signal, "SIGTERM"):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
for line in sys.stdin:
    message = json.loads(line)
    kind = message["message"]
    if kind == "close":
        break
    answer = session.answer(message)
    before(kind, answer)
    if kind == "hello" and fault == "digest":
        answer["description_sha256"] = "0" * 64
    if kind == "hello" and fault == "protocol":
        answer.update(protocol="ofs-unit-v2", features=["batch"])
    if kind == "open" and fault == "names":
        answer["inputs"] = answer["inputs"][::-1]
    if kind == "calculate":
        answer = altered(answer)
    if kind == "linearize" and fault == "matrix":
        del answer["J"][0]
    send(json.dumps(answer).replace('"INF"', "1e999") + "\\n")
if fault == "deaf":
    hang()
'''


def package(
    place: Path,
    source: Path = SHIFT,
    *,
    files: Mapping[str, str] | None = None,
    change: Mapping[str, Any] | None = None,
) -> Path:
    """A copy of the example `source` in `place`, its line ends LF on every platform, with `files`
    written over it and the members `change` of its description replaced. Every file is listed."""
    shutil.copytree(source, place, ignore=shutil.ignore_patterns("__pycache__", "README.md"))
    for copied in place.iterdir():
        copied.write_bytes(copied.read_bytes().replace(b"\r\n", b"\n"))
    for name, text in (files or {}).items():
        (place / name).write_text(text, encoding="utf-8", newline="\n")
    path = place / "external-unit.json"
    document = {**json.loads(path.read_text("utf-8")), **(change or {})}
    document["files"] = sorted({*document["files"], *(files or {})})
    path.write_text(json.dumps(document, indent=1), encoding="utf-8", newline="\n")
    return place


def faulty(place: Path, fault: str) -> Path:
    command = ["{python}", "faulty.py", fault]
    return package(place, files={"faulty.py": FAULTY}, change={"command": command})


def program(place: Path, python: str = sys.executable) -> ExternalProgram:
    return ExternalProgram(read_description("external-unit.json", place), place, Path(python))


def interface(of: ExternalProgram, unit: str = "R1") -> ExternalInterface:
    """What the unit's declaration makes of a description whose ports are all connected (WO5)."""
    document = of.description.document
    names = [c["name"] for c in document["components"]]
    counts = [formula_counts(c["formula"]) for c in document["components"]]
    elements = sorted({e for found in counts for e in found})
    rows = [[float(found.get(e, 0)) for found in counts] for e in elements]
    keep = [i for i in range(len(rows)) if np.linalg.matrix_rank(rows[: i + 1]) == i + 1]
    nominal = document["nominal"]["n_total"]
    return ExternalInterface(
        unit=unit,
        ports=tuple(
            ExternalPort(
                p["name"],
                p["direction"] == "inlet",
                nominal[p["name"]],
                pressure_given=p["pressure"] == "given",
                rests=p["zero_flow"] == "accepted",
            )
            for p in document["ports"]
        ),
        conserved=Conserved(
            tuple(elements[i] for i in keep), tuple(names), np.array([rows[i] for i in keep])
        ),
        parameters=tuple(
            Movable(p["name"], p["default"], p["call_range"]["min"], p["call_range"]["max"])
            for p in document["parameters"]
            if p["movable"]
        ),
        call=tuple(Range(r["quantity"], r["min"], r["max"]) for r in document["ranges"]["call"]),
        repeatability=document["repeatability"],
        defect=document["element_defect"],
        linearizes=document["derivatives"]["method"] != "none",
    )


def opening(of: ExternalProgram, **settings: float) -> Opening:
    """`open` for all ports; the settings are the defaults, but for those given."""
    document, unit = of.description.document, interface(of)
    fixed = {p["name"]: p["default"] for p in document["parameters"] if not p["movable"]}
    return Opening(
        ports=tuple(p["name"] for p in document["ports"]),
        components=unit.components,
        molar_masses=dict.fromkeys(unit.components, 0.028),
        inputs=unit.input_ids,
        outputs=unit.output_ids,
        settings={**fixed, **settings},
    )


def law(place: Path) -> Any:
    """The module `model` of the package at `place`, which imports its own `ofs_unit`; neither is
    left in `sys.modules`."""
    kept, sys.path[:0] = sys.dont_write_bytecode, [str(place)]
    sys.dont_write_bytecode = True
    try:
        return importlib.import_module("model")
    finally:
        sys.dont_write_bytecode = kept
        sys.path.remove(str(place))
        for name in ("model", "ofs_unit"):
            sys.modules.pop(name, None)


def session(place: Path, unit: str = "R1", **options: Any) -> ExternalSession:
    """A session with the package at `place`; its private directory is beside it."""
    found = program(place)
    settings = options.pop("settings", {})
    directory = place.parent / f"{place.name}-{unit}"
    return ExternalSession(unit, found, opening(found, **settings), directory, **options)
