"""Runs in time that write their trajectory and their checkpoints to a directory, and the same runs
resumed from one of them. Not collected. As a program it resumes in a process of its own:
`resume_runs.py <case> <order> <checkpoint file> <directory>`.

`drum` is the cubic drum of `cubic_drum.prototype`: liquid appears, the duty jumps, liquid leaves.
`tank` has no property method: one amount fed by a saw tooth, and two events that switch its outlet
rate, so that a function that fired stays below its band while the next checkpoint is written, and
the slides count. A third function touches zero at `TOUCH`, the time of a checkpoint."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "f5")]

from loop_support import (  # type: ignore[import-not-found]  # noqa: E402
    SpecProblem,
    bdf,
    loop_problem,
    output,  # noqa: E402
)
from loop_support import opened as opened_at  # noqa: E402

from openflowsheet.canonical import canonical_json, document_sha256  # noqa: E402
from openflowsheet.dynamic.checkpoint import Envelope  # noqa: E402
from openflowsheet.dynamic.events import Event  # noqa: E402
from openflowsheet.dynamic.inputs import TimeInput  # noqa: E402
from openflowsheet.dynamic.ledger import Balance, ConnectionTerm  # noqa: E402
from openflowsheet.dynamic.reader import Volume  # noqa: E402
from openflowsheet.dynamic.record import Recorder  # noqa: E402
from openflowsheet.dynamic.resume import BODY_SCHEMA, Checkpoints  # noqa: E402
from openflowsheet.dynamic.stepper import (  # noqa: E402
    BDF_FIXED1,
    Along,
    RunProblem,
    RunResult,
    StepSettings,
    resume,
    run,
)
from openflowsheet.dynamic.trajectory import TrajectoryWriter  # noqa: E402
from openflowsheet.units_v2.types import DiscreteState, EventAction  # noqa: E402

#: By case: the step length, s, and the accepted steps between checkpoints.
SETTINGS: Final = {"drum": (2.0, 10), "tank": (0.25, 9)}

#: The end of the first step after the saw tooth's break at 9 s, where a checkpoint is due.
TOUCH: Final = 9.25


def tank() -> RunProblem:
    """N' = F(t) - k N in mol/s, y = 2 N. k goes to 1.5 above 1.6 mol and back to 0.5 below 0.9."""
    problem = SpecProblem(
        ["N", "y"],
        [
            ("hold", lambda x, p: p["feed"] - p["k"] * x["N"], "N"),
            ("double", lambda x, p: x["y"] - 2.0 * x["N"], None),
        ],
        {"feed": 0.0, "k": 0.5},
    )
    events = [
        Event("high", "above", "rising", 0, (EventAction("assign", "k", 1.5),)),
        Event("low", "below", "falling", 0, (EventAction("assign", "k", 0.5),)),
        Event("seen", "clock", "either", 0),
        Event("near", "touching", "falling", 0),
    ]
    outputs = [
        output("above", lambda x, p: x["y"] - 3.2, "molar_flow"),
        output("below", lambda x, p: x["N"] - 0.9, "molar_flow"),
        output("clock", lambda x, p: p["t"] - 7.1),
        output("touching", lambda x, p: (p["t"] - TOUCH) * (p["t"] - TOUCH)),
    ]
    saw = TimeInput("feed", "piecewise_linear", (0.0, 4.0, 9.0, 13.0, 20.0), (2, 0.6, 2.2, 0.4, 2))
    return loop_problem(  # type: ignore[no-any-return]
        problem,
        20.0,
        events=events,
        outputs=outputs,
        states=[DiscreteState("k", "probe", None, 0.5)],
        inputs=[saw],
        volumes=[Volume("V#cv", "V", ("N",), (1.0,))],
        balances=[Balance("N", "hold", "amount", (ConnectionTerm(-1, ("y",), (0.25,)),))],
    )


def drum() -> tuple[Any, Callable[[], tuple[RunProblem, Any]]]:
    from cubic_drum import (  # type: ignore[import-not-found]  # noqa: PLC0415
        DRUM,
        P_OUT,
        documents,
        duty,
        filled,
        molar_volume,
        opened,
        outlet_pressures,
    )

    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    revision = outlet_pressures(documents([volume]), P_OUT)
    found = filled(revision, [duty([40.0], [-1.4e4, 1.0e4])], 80.0)
    return found, lambda: opened(found)


class Probe:
    """One case at one order, its files under `directory`."""

    def __init__(
        self, case: str, order: int, directory: Path, interval: float | None = None
    ) -> None:
        self.case, self.directory = case, directory
        self.interval: float | None = interval
        h, self.every = SETTINGS[case]
        self.settings = StepSettings(h, integrator=BDF_FIXED1 if order == 1 else bdf(order))
        self.checkpoints: list[str] = []

    def _timed(self, given: RunProblem) -> RunProblem:
        """`given` with this probe's record interval."""
        horizon = replace(given.spec.horizon, interval=self.interval)
        return replace(given, spec=replace(given.spec, horizon=horizon))

    def write(self, name: str, data: bytes) -> None:
        path = self.directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def envelope(self, given: RunProblem) -> Envelope:
        inputs = {"case": document_sha256([self.case, self.every])}
        label = given.problem.compiled.spec.label
        route = (self.settings.integrator.id, "1")
        return Envelope(("probe", "1.0.0"), route, inputs, label, (), BODY_SCHEMA)

    def _outputs(
        self, given: RunProblem, earlier: list[dict[str, Any]]
    ) -> tuple[TrajectoryWriter, Recorder, Checkpoints]:
        ids, model = given.problem.variable_ids, given.problem.compiled.spec.label
        writer = TrajectoryWriter(self.write, "probe", model, ids, earlier=earlier)

        recorder = Recorder(writer.append, given.policy)

        def put(body: dict[str, Any]) -> None:
            recorder.flush()
            writer.close_chunk()
            found = self.envelope(given).document(body, writer.last_chunk, 0)
            name = f"checkpoint-{writer.last_chunk:06d}.json"
            self.write(name, canonical_json(found))
            self.write(
                f"manifest-{writer.last_chunk:06d}.json", canonical_json(writer.manifest(False))
            )
            self.checkpoints.append(name)

        return writer, recorder, Checkpoints(put, self.every)

    def _ended(self, writer: TrajectoryWriter, recorder: Recorder, result: RunResult) -> RunResult:
        recorder.flush()
        self.interpolated = recorder.interpolated
        writer.close_chunk()
        self.write("manifest.json", canonical_json(writer.manifest(True)))
        self.write("ledger.json", canonical_json(result.ledger_document()))
        end = None if result.end is None else [result.end.code, dict(result.end.params)]
        groups = result.groups_before + len(result.groups)
        self.write("end.json", canonical_json([end, result.steps, result.solves, groups]))
        return result

    def run(self) -> RunResult:
        if self.case == "tank":
            given = self._timed(tank())
            start = opened_at(given.problem, {"N": 1.0, "y": 2.0})
        else:
            given, start = drum()[1]()
            given = self._timed(given)
        writer, recorder, checkpoints = self._outputs(given, [])
        result = run(given, start, self.settings, Along(recorder, checkpoints))
        return self._ended(writer, recorder, result)

    def resume(self, checkpoint: Path, change: Callable[[Any], None] | None = None) -> RunResult:
        """`change` alters the body first."""
        if self.case == "tank":
            given = self._timed(tank())
        else:
            from openflowsheet.application.v2_dynamic_run import run_problem  # noqa: PLC0415

            given = self._timed(run_problem(drum()[0]))
        body = self.envelope(given).body_of(json.loads(checkpoint.read_bytes()))
        if change is not None:
            change(body)
        beside = checkpoint.with_name(checkpoint.name.replace("checkpoint", "manifest"))
        writer, recorder, checkpoints = self._outputs(
            given, json.loads(beside.read_bytes())["chunks"]
        )
        result = resume(given, body, self.settings, Along(recorder, checkpoints))
        return self._ended(writer, recorder, result)


def differing(whole: Path, part: Path, checkpoint: str) -> list[str]:
    """The files of the run in `whole` after `checkpoint` that the resumed one in `part` has not,
    or has with other bytes, or has beside them."""
    after = {p.relative_to(whole).as_posix() for p in whole.rglob("*.*") if p.is_file()}
    upto = int(checkpoint[-11:-5])
    after = {n for n in after if not n[-10:-4].isdigit() or int(n[-10:-4]) > upto}
    after = {n for n in after if not n[-11:-5].isdigit() or int(n[-11:-5]) > upto}
    made = {p.relative_to(part).as_posix() for p in part.rglob("*.*") if p.is_file()}
    same = {n for n in after & made if (whole / n).read_bytes() == (part / n).read_bytes()}
    return sorted((after | made) - same)


if __name__ == "__main__":
    case, order, checkpoint, directory = sys.argv[1:]
    Probe(case, int(order), Path(directory)).resume(Path(checkpoint))
