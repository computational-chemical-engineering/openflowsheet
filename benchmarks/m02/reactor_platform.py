"""`c1.reactor` measured on this platform (`docs/design/X07b-c1-windows.md` sections 5 and 7; ADR
0033 Amendment 1, D4): the environment built from its pins, 20 handshakes and the ten points.

    python benchmarks/m02/reactor_platform.py STEP --work DIR --report DIR

The CI job `reactor` makes one call per step; `all` runs them in order. A step never needs an
earlier one to have passed: it records and prints what it can, and its exit status is 1 if it
failed. One dispatch then shows everything there is to repair.

- `build`: `env build` from the public repository into `--work`. Recorded: its exit status and its
  whole error, each command it ran with its whole stderr, the four hashes and the longest path, both
  also when the build failed, taken from the partial build before it is removed. After a
  failed install the pins are tried one by one, so that every one that fails is named. A partial
  build is kept, so that the later steps have something to judge; the build has failed all the same;
- `verify-before`, `verify-after`: `env verify`, with its differences;
- `probe`: each library the child needs, imported by the environment's Python in a process of its
  own: a missing module or DLL is named here, for each library and not only for the first;
- `handshakes`: E2's twenty, each with its status, message, stderr and time; the first two
  fingerprints whole. After two failures in a row the rest are not started;
- `points`: the ten points under the registered variant v4 (`reactor_platform_gates.py` has their
  stored answers), each written when it ends;
- `report`: the gates and the answers in one place; it fails unless every gate is met.

`<report>/reactor-platform-<platform>.json` is a measurement (`judged: false`). The program refuses
the reactor's child on Windows until these gates are judged there, so `launch` is replaced here, and
only here, by one with `allow_unregistered`; it also bounds one launch's time (the variant allows
7560 s) and keeps each launch's end. The child, its command, its variables and its request are the
program's own.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final
from unittest import mock

REPO: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(REPO)]

from benchmarks.m02 import reactor_platform_gates as gates  # noqa: E402
from benchmarks.m02.reactor_platform_env import (  # noqa: E402
    Entry,
    Leg,
    build,
    facts,
    probe,
    verify,
)
from openflowsheet.adapters.experiments import backends  # noqa: E402
from openflowsheet.adapters.experiments.runner import ExperimentRunner  # noqa: E402
from openflowsheet.adapters.experiments.store import ExperimentStore, ListArtifactSink  # noqa: E402
from openflowsheet.adapters.external import launcher, protocol  # noqa: E402
from openflowsheet.adapters.pymrm import child  # noqa: E402
from openflowsheet.canonical import document_sha256  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.models.c1 import COMPONENTS  # noqa: E402
from openflowsheet.models.c1.boundary import PERMEATE_OUTLET_PRESSURE, TubeInlet  # noqa: E402
from openflowsheet.thermo import StreamState  # noqa: E402
from openflowsheet.thermo.pr_c1 import PrC1Provider  # noqa: E402

PROBE: Final = REPO / "benchmarks" / "m01" / "reactor-probe.json"
TEMPERATURES: Final = (653.15, 673.15, 693.15)
CONTEXT: Final = EvaluationContext(model_version="x07b-reactor", constants_sha256="0" * 64)
#: The most one launch may take: E2's bound is 60 s and the slowest point took 79 s on Linux.
HANDSHAKE_LIMIT_S: Final = 180.0
POINT_LIMIT_S: Final = 600.0


def _show(name: str, entry: Any) -> None:
    print(f"--- {name}", json.dumps(entry, indent=1, ensure_ascii=False), sep="\n", flush=True)


# -- the child -------------------------------------------------------------------------------------


@contextlib.contextmanager
def observed_launches(leg: Leg) -> Iterator[list[Entry]]:
    """The program's `launch` with `allow_unregistered` and a bound on the time, and what each
    launch ended with. The environment is looked for under `--work`."""
    seen: list[Entry] = []

    def launch(
        program: launcher.ChildProgram,
        request: Mapping[str, Any],
        directory: Path,
        limits: launcher.Limits,
        **options: Any,
    ) -> launcher.LaunchResult:
        handshake = options.get("handshake", False)
        bound = HANDSHAKE_LIMIT_S if handshake else POINT_LIMIT_S
        limits = launcher.Limits(min(limits.timeout_s, bound), limits.kill_grace_s)
        result = launcher.launch(
            program, request, directory, limits, allow_unregistered=True, **options
        )
        stderr = directory / protocol.STDERR_FILE
        end = {
            "handshake": handshake,
            "status": result.status,
            "message": result.message,
            "exit_code": result.exit_code,
            "wall_s": result.wall_s,
            "startup_s": result.timing.get("startup_s"),
            "stderr": stderr.read_text("utf-8", errors="replace") if stderr.is_file() else None,
        }
        seen.append(end)
        return result

    variable = {backends.EXTERNAL_ROOT_VARIABLE: str(leg.external)}
    with mock.patch.dict(os.environ, variable), mock.patch.object(backends, "launch", launch):
        yield seen


def _differing(first: Mapping[str, Any], other: Mapping[str, Any]) -> list[str]:
    """The names, one level deep, at which two fingerprints differ."""
    found = []
    for name in sorted(first.keys() | other.keys()):
        a, b = first.get(name), other.get(name)
        if isinstance(a, dict) and isinstance(b, dict):
            found += [
                f"{name}.{key}" for key in sorted(a.keys() | b.keys()) if a.get(key) != b.get(key)
            ]
        elif a != b:
            found.append(name)
    return found


def handshakes(leg: Leg, entry: Entry) -> bool:
    runs: list[Entry] = entry.setdefault("runs", [])
    prints: list[Entry] = entry.setdefault("fingerprints", [])
    first: Mapping[str, Any] | None = None
    with observed_launches(leg) as seen:
        for number in range(1, gates.HANDSHAKES + 1):
            backend = backends.OutOfProcessBackend(leg.variant)
            environment = backend.environment(leg.work / "h" / str(number))
            run = {**seen[-1], "fingerprint_sha256": None}
            if environment.fingerprint is not None:
                run["fingerprint_sha256"] = environment.sha256
                first = first or environment.fingerprint
                run["differs_from_the_first_at"] = _differing(first, environment.fingerprint)
                if len(prints) < 2:
                    prints.append(dict(environment.fingerprint))
            runs.append(run)
            leg.save()
            if [one["status"] == "completed" for one in runs[-2:]] == [False, False]:
                entry["stopped"] = f"after {number} handshakes: two failures in a row"
                break
    good = [one for one in runs if one["status"] == "completed"]
    entry["wall_s"] = [one["wall_s"] for one in runs]
    return len(good) == gates.HANDSHAKES and len({one["fingerprint_sha256"] for one in good}) == 1


# -- the ten points --------------------------------------------------------------------------------


def _facts_of(document: Mapping[str, Any]) -> Entry:
    """What the gates and a reader need of one evaluation's `execution` facts."""
    diagnostics = document.get("diagnostics") or {}
    stages = {
        name: stage
        for name, stage in (diagnostics.get("stages") or {}).items()
        if isinstance(stage, dict)
    }
    defects = (diagnostics.get("element_defect_rel") or {}).values()
    timing = document.get("timing") or {}
    # A screened non-finite defect is null (M02 design note 14.5 D2): then there is no maximum.
    finite = None if not defects or None in defects else max(abs(value) for value in defects)
    return {
        "status": document.get("status"),
        "stage": document.get("stage"),
        "message": document.get("message"),
        "tube_outlet": document.get("tube_outlet"),
        "outlet_hex": gates.outlet_hex(document.get("tube_outlet")),
        "stages_accepted": {name: stage.get("accepted") for name, stage in stages.items()},
        "stage_steps": {name: stage.get("steps") for name, stage in stages.items()},
        "element_defect_max": finite,
        "dP_over_P": diagnostics.get("dP_over_P"),
        "u_ret_min": diagnostics.get("u_ret_min"),
        "continuation": diagnostics.get("continuation"),
        **{name: timing.get(name) for name in ("wall_s", "startup_s", "solve_s")},
    }


class Points:
    """The ten points: three by the evaluation seam, seven through M01's boundary."""

    def __init__(self, leg: Leg) -> None:
        self.variant = leg.variant
        self.work = leg.work / "p"
        self.pinned = json.loads(PROBE.read_text(encoding="utf-8"))["pinned"]
        self.runner = ExperimentRunner(
            ExperimentStore(self.work / "s", ListArtifactSink()),
            PrC1Provider(),
            CONTEXT,
            job_id="x07b-reactor",
        )

    def direct(self, name: str, switches: dict[str, str]) -> Entry:
        """G10's direct point with an evidence switch or none, in a backend of its own."""
        flow, temperature = self.pinned["F_ret_in_mol_s"], self.pinned["T_in_K"]
        tube = TubeInlet(
            flow=flow,
            composition=tuple(self.pinned["y_in"]),
            temperature=temperature,
            outlet_pressure=self.pinned["P_in_Pa"],
            coolant_flow=self.variant.sweep_ratio * flow,
            coolant_composition=(0.0, 1.0, 0.0, 0.0, 0.0),
            coolant_temperature=temperature,
            coolant_outlet_pressure=PERMEATE_OUTLET_PRESSURE,
        )
        backend = backends.OutOfProcessBackend(self.variant, test_environment=switches or None)
        environment = backend.environment(self.work / f"{name}-h")
        if environment.failure is not None:
            return {"status": environment.failure.status, "message": environment.failure.message}
        progress = launcher.LaunchProgress()
        ended = backend.evaluate(tube, self.work / name, progress, None)
        names = ("status", "stage", "message", "tube_outlet", "diagnostics", "timing")
        return _facts_of({name: getattr(ended, name) for name in names})

    def boundary(self, inlet: StreamState, *, bypass: bool = False) -> Entry:
        outcome = self.runner.run(
            self.variant, inlet, COMPONENTS, 1.0, cache="bypass" if bypass else "use"
        )
        attempt = outcome.attempts[-1]
        return {
            **_facts_of(attempt["execution"]),
            "envelope_status": outcome.envelope["status"],
            "envelope_code": outcome.envelope["code"],
            "attempts": len(outcome.attempts),
            "repeat_bitwise_equal": attempt["repeat_bitwise_equal"],
        }

    def nominal(self, temperature: float) -> StreamState:
        return StreamState(tuple(self.pinned["inlet_n_mol_s"]), temperature, self.pinned["P_in_Pa"])

    def all(self) -> dict[str, Callable[[], Entry]]:
        steps: dict[str, Callable[[], Entry]] = {
            gates.NOMINAL: lambda: self.direct("nominal", {}),
            "direct S2 dt_init 1e-1": lambda: self.direct("s2", {child.S2_DT_INIT_VARIABLE: "0.1"}),
            gates.BACKFLOW: lambda: self.direct("backflow", {child.BACKFLOW_ALT_VARIABLE: "1"}),
        }
        for value in TEMPERATURES:
            state = self.nominal(value)
            steps[f"boundary T_in {value}"] = lambda state=state: self.boundary(state)  # type: ignore[misc]
        again = self.nominal(self.pinned["T_in_K"])
        for label in gates.REPEATS:
            steps[label] = lambda: self.boundary(again, bypass=True)
        inlets = json.loads(gates.REACTOR_BOX.read_text(encoding="utf-8"))["inlets"]
        for label, key in gates.CONTINUATION.items():
            (inlet,) = [one for one in inlets if one["key"] == key]
            state = StreamState(tuple(inlet["n"]), inlet["T_K"], inlet["P_Pa"])
            steps[label] = lambda state=state: self.boundary(state)  # type: ignore[misc]
        return steps


def points(leg: Leg, entry: Entry) -> bool:
    runs: dict[str, Entry] = entry.setdefault("runs", {})
    with observed_launches(leg) as seen:
        for label, step in Points(leg).all().items():
            before = len(seen)
            try:
                runs[label] = step()
            except Exception:  # one point's failure must not cost the run the others
                runs[label] = {"error": traceback.format_exc()}
            failed = [end for end in seen[before:] if end["status"] != "completed"]
            if failed:
                runs[label]["failed_launches"] = failed
            leg.save()
            print(
                f"{label}: {runs[label].get('status')}, {runs[label].get('wall_s')} s", flush=True
            )
            if len(seen) > before and all(end["handshake"] for end in seen[before:]):
                entry["stopped"] = f"at {label!r}: the handshake failed"
                break
    return all(gates.accepted(run) for run in runs.values())


# -- the answers -----------------------------------------------------------------------------------


def report(leg: Leg, entry: Entry) -> bool:
    record = leg.record
    entry.update(gates.gates(record))
    built, shaken = record.get("build", {}), record.get("handshakes", {})
    runs = shaken.get("runs", [])
    _show(
        "answers",
        {
            "env build": {name: built.get(name) for name in ("exit", "wall_s", "stderr", "error")},
            "hashes": built.get("hashes"),
            "longest path": built.get("longest_path"),
            "env verify": {
                name: {key: record.get(name, {}).get(key) for key in ("exit", "stderr", "error")}
                for name in ("verify-before", "verify-after")
            },
            "libraries that do not import": {
                name: one
                for name, one in record.get("probe", {}).items()
                if isinstance(one, dict) and one.get("exit") != 0
            },
            "first handshake": runs[0] if runs else shaken,
            "fingerprints": [document_sha256(one) for one in shaken.get("fingerprints", [])],
            "handshake times": shaken.get("wall_s"),
            "point times": {
                label: run.get("wall_s")
                for label, run in record.get("points", {}).get("runs", {}).items()
            },
        },
    )
    return all(gate["met"] is True for gate in entry.values())


STEPS: Final[dict[str, Callable[[Leg, Entry], bool]]] = {
    "build": build,
    "verify-before": verify,
    "probe": probe,
    "handshakes": handshakes,
    "points": points,
    "verify-after": verify,
    "report": report,
}


def run_step(leg: Leg, name: str) -> bool:
    """One step: its entry is new, kept in the record whatever happens, and printed."""
    key = "gates" if name == "report" else name
    leg.load()
    leg.record = {
        "record": "x07b-reactor-platform",
        "version": 1,
        "judged": False,
        "specification": "docs/design/X07b-c1-windows.md sections 5 and 7",
        "variant": {"variant_id": gates.VARIANT_ID, "sha256": leg.variant.sha256},
        **leg.record,
        "facts": facts(),
        key: {},
    }
    entry: Entry = leg.record[key]
    try:
        passed = STEPS[name](leg, entry)
    except Exception:
        entry["error"] = traceback.format_exc()
        passed = False
    leg.save()
    _show(name, entry)
    print(f"--- {name}: {'passed' if passed else 'FAILED'}", flush=True)
    return passed


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=[*STEPS, "all"])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    arguments = parser.parse_args(argv)
    leg = Leg(arguments.work.resolve(), arguments.report.resolve())
    leg.external.mkdir(parents=True, exist_ok=True)
    leg.report.mkdir(parents=True, exist_ok=True)
    names = list(STEPS) if arguments.step == "all" else [arguments.step]
    results = [run_step(leg, name) for name in names]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
