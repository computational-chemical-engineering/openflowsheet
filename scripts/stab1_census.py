"""STAB1's end-to-end measurements (ADR 0064 Amendment 5, E-F5-12): A14's census and A12's cost.

**Census (STAB1.A14, STAB1 §9).** Every certified `pass` of the stability check at C > 1 is
re-judged by an oracle that does not search: on the method's face, against the claim's reference
plane d, tm on **both outer roots** (the least and the largest present root index) of every
candidate fluid model, at every point of a fixed grid; S = 2 on STAB1 §8's logit grid without its
per-state windows (`verify.tpd_search.scan_grid`, 961 points, DECISION STAB1-close-2), S = 3 on
u_k = ln(x_k / x_3), k = 1, 2, over [-60, 60]^2 at step 0.5 (58 081 points). A grid point with
tm < -tau_tm on a present outer root is a witness (Corollary 1). A certified pass with a witness
on a production face is a STOP (§9); one on a test double (a constructed face of the suites, such
as E-VS1-6.7's narrow basin) is listed; the counts by support size go to the decisions file.

A certified pass is the `phase_admissibility.<point>.stability` row `pass` that
`verify.phase_check._many` returns (the verifier's C > 1 path, wrapped here; nothing it returns
is changed). The rows are collected while a pytest selection runs (`collect`) or while F5 cold,
c1 and c2 run on the direct route (`f5`; c1, c2 as `benchmarks/perf/protocol.json`'s F5
changes); each collector writes one JSON line per certified pass. `report` merges the files.

**Cost (STAB1.A12', the STAB1 review's criterion replacing A12's 15 % band, which stays recorded
as missed).** F5's case on the direct route twice, the trial set as registered (F5-trials-v2) and
forced to F5-trials-v1 at every stability test: the face evaluations inside the trial jobs
(`phase.trials.evaluate_point` calls under `run_trial_set`), the tests, the tests where the skip
rule S dropped job 2, and job 2's own face evaluations. PASS iff (i) no test runs job 2 after an
earlier job retained a witness (S applied) and (ii) job 2 costs at most 10 face evaluations per
run on average. v2 - v1 on v2's own flow is reported as information, with no band (A12' (iv)).
`cost --no-skip` runs v2 with S off, the falsifier of (i).

    PYTHONPATH=src:.:scripts python scripts/stab1_census.py collect OUT.jsonl -- tests/f5 ...
    PYTHONPATH=src:.:scripts python scripts/stab1_census.py f5 OUT.jsonl
    PYTHONPATH=src:.:scripts python scripts/stab1_census.py report OUT.jsonl ...
    PYTHONPATH=src:.:scripts python scripts/stab1_census.py cost [--no-skip]
    PYTHONPATH=src:.:scripts python scripts/stab1_census.py records   # FL1.A14's records

Each prints one summary line (`SUMMARY ...` or `PASS`/`FAIL ...`). Thread pins: set
OPENBLAS/OMP/MKL_NUM_THREADS=1 (the corpus's).
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import sys
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Final

import numpy as np

ROOT: Final = Path(__file__).resolve().parents[1]
#: S = 3's grid: u_k over [-60, 60] at step 0.5 (STAB1.A14).
TERNARY_U: Final = np.arange(-120, 121) / 2.0
#: Evaluations per face call (the S = 3 grid is evaluated in slices).
CHUNK: Final = 8192
#: A12' (ii): job 2's mean face evaluations per run, at most (STAB1 review, STAB1-close-Q1).
JOB2_EVALUATIONS: Final = 10


def _bits(value: float) -> str:
    return struct.pack("<d", float(value)).hex()


def _grid(support: Sequence[int], size: int) -> tuple[np.ndarray, np.ndarray]:
    """The census grid over `support` (S = 2 or 3) as amounts in the face's order, with u."""
    from openflowsheet.verify.tpd_search import scan_grid  # noqa: PLC0415

    if len(support) == 2:
        u = scan_grid()
        n = np.zeros((u.size, size))
        n[:, support[0]] = 1.0 / (1.0 + np.exp(-u))
        n[:, support[1]] = 1.0 / (1.0 + np.exp(u))
        return n, u[:, None]
    u1, u2 = np.meshgrid(TERNARY_U, TERNARY_U, indexing="ij")
    u = np.column_stack([u1.ravel(), u2.ravel()])
    top = np.maximum(u.max(axis=1), 0.0)
    e = np.exp(np.column_stack([u, np.zeros(len(u))]) - top[:, None])
    x = e / e.sum(axis=1, keepdims=True)
    n = np.zeros((len(u), size))
    for k, j in enumerate(support):
        n[:, j] = x[:, k]
    return n, u


def census_scan(face: Any, temperature: float, pressure: float, reference: Any) -> dict[str, Any]:
    """The census at one certified pass: per candidate model, the least tm on either outer
    root, its u and the grid witnesses (tm < -tau_tm); `support` the claim's support size."""
    from openflowsheet.verify.tpd_search import TAU_TM, _candidates, _plane  # noqa: PLC0415

    _, d, on, _ = _plane(face, temperature, pressure, reference)
    support = [int(j) for j in np.flatnonzero(on)]
    found: dict[str, Any] = {"support": len(support), "witnesses": 0, "least": None, "models": {}}
    if len(support) not in (2, 3):
        found["scanned"] = False
        return found
    found["scanned"] = True
    n, u = _grid(support, on.size)
    log_n = np.log(n[:, support])
    for model in _candidates(face):
        least: tuple[float, list[float]] | None = None
        witnesses = unanswered = 0
        for start in range(0, len(n), CHUNK):
            part = n[start : start + CHUNK]
            points = len(part)
            values = face.evaluate(
                model, np.full(points, temperature), np.full(points, pressure), part
            )
            present = np.asarray(values.present, dtype=bool)  # (R, N)
            ln_phi = np.asarray(values.ln_phi.value)  # (R, N, C)
            answered = present.any(axis=0)
            unanswered += int((~answered).sum())
            first = np.argmax(present, axis=0)
            last = present.shape[0] - 1 - np.argmax(present[::-1], axis=0)
            rows = np.arange(points)
            for root in (first, last):
                at = ln_phi[root, rows][:, support]
                tm = np.sum(part[:, support] * (log_n[start : start + points] + at - d[support]), 1)
                tm = np.where(answered, tm, np.inf)
                witnesses += int((tm < -TAU_TM).sum())
                k = int(np.argmin(tm))
                if np.isfinite(tm[k]) and (least is None or tm[k] < least[0]):
                    least = (float(tm[k]), [float(v) for v in u[start + k]])
        found["models"][model] = {
            "least": None if least is None else least[0],
            "u": None if least is None else least[1],
            "witnesses": witnesses,
            "unanswered": unanswered,
        }
        found["witnesses"] += witnesses
        if least is not None and (found["least"] is None or least[0] < found["least"]):
            found["least"] = least[0]
    return found


class Recorder:
    """Wraps `phase_check._many`; every certified C > 1 stability `pass` is scanned once per
    distinct state and written as one JSON line (with every test id that certified it)."""

    def __init__(self, out: Path) -> None:
        self.out = out
        self.seen: dict[tuple[Any, ...], dict[str, Any]] = {}
        self.original: Callable[..., Any] | None = None

    def install(self) -> None:
        from openflowsheet.verify import phase_check  # noqa: PLC0415

        self.original = phase_check._many
        recorder = self

        def many(method: Any, point: Any, *rest: Any, **keywords: Any) -> Any:
            assert recorder.original is not None
            rows = recorder.original(method, point, *rest, **keywords)
            try:
                recorder.record(method, point, rows)
            except Exception as error:  # noqa: BLE001 - a census failure is recorded, not raised
                recorder.write({"point": point.point_id, "error": repr(error)[:300]})
            return rows

        phase_check._many = many

    def uninstall(self) -> None:
        from openflowsheet.verify import phase_check  # noqa: PLC0415

        if self.original is not None:
            phase_check._many = self.original
            self.original = None

    def write(self, row: dict[str, Any]) -> None:
        row["test"] = os.environ.get("PYTEST_CURRENT_TEST", self.case).split(" (")[0]
        with self.out.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row) + "\n")

    case = "-"

    def record(self, method: Any, point: Any, rows: Sequence[Any]) -> None:
        from openflowsheet.verify import phase_check  # noqa: PLC0415

        stability = [r for r in rows if r.id.endswith(".stability")]
        if not stability or stability[0].result != "pass":
            return
        claim = phase_check._claimed(method, point)
        if isinstance(claim, str):
            self.write({"point": point.point_id, "unclaimed": claim})
            return
        face, claimed, reference, _ = claim
        ref = claimed[reference]
        # within one test (a face's id is reused once it is collected)
        key = (
            os.environ.get("PYTEST_CURRENT_TEST", self.case),
            id(face),
            _bits(point.temperature),
            _bits(point.pressure),
            ref.model,
            ref.root,
            tuple(_bits(v) for v in ref.x),
        )
        if key not in self.seen:
            self.seen[key] = census_scan(face, point.temperature, point.pressure, ref)
        found = self.seen[key]
        self.write(
            {
                "point": point.point_id,
                "method": type(method).__name__,
                "face": f"{type(face).__module__}.{type(face).__qualname__}",
                "T": point.temperature,
                "P": point.pressure,
                "reference": [ref.model, ref.root, list(ref.x)],
                "phases": [label for label, _ in point.phases],
                "state": "-".join(key[2:4]) + "-" + "-".join(key[6]),
                **found,
            }
        )


@contextmanager
def recording(out: Path) -> Iterator[Recorder]:
    recorder = Recorder(out)
    recorder.install()
    try:
        yield recorder
    finally:
        recorder.uninstall()


class _Plugin:
    def __init__(self, recorder: Recorder) -> None:
        self.recorder = recorder

    def pytest_configure(self, config: Any) -> None:
        self.recorder.install()

    def pytest_unconfigure(self, config: Any) -> None:
        self.recorder.uninstall()


def collect(out: Path, pytest_args: Sequence[str]) -> int:
    import pytest  # noqa: PLC0415

    out.write_text("", encoding="utf-8")
    code = pytest.main(
        ["-q", "-p", "no:cacheprovider", *pytest_args], plugins=[_Plugin(Recorder(out))]
    )
    print(f"SUMMARY collect {out.name}: pytest exit {int(code)} (test results do not matter here)")
    return 0


def _f5_document(change: str | None) -> dict[str, Any]:
    """F5's revision on the direct route (`tests/f6/test_record_admission.case_revision`, the
    PERF F5D case), with the PERF runner's c1 or c2 change (`benchmarks/perf/fixtures.py`)."""
    for part in ("tests/f6", "tests", "scripts", ""):
        if str(ROOT / part) not in sys.path:
            sys.path.insert(0, str(ROOT / part))
    from test_record_admission import case_revision  # noqa: PLC0415

    document = case_revision()
    if change is not None:
        from benchmarks.perf.fixtures import changed_specifications  # noqa: PLC0415

        document["specifications"] = changed_specifications(document, change)
    return document


def _f5_run(change: str | None) -> Any:
    from openflowsheet.application import v2_compiled_run as vr  # noqa: PLC0415
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.operations import dispatch  # noqa: PLC0415

    document = _f5_document(change)
    from test_record_admission import _projections  # noqa: PLC0415
    from test_route_c3 import RUN_POLICY  # noqa: PLC0415

    cwd = Path.cwd()
    os.chdir(ROOT / "tests/f6")
    try:
        with LocalApplication.in_memory() as app:
            records = {"format": "record-v2-json", "content": json.dumps(_projections())}
            dispatch(app, "register_record", {"file": records})
            return vr.run_v2_compiled(document, app._core.records, RUN_POLICY)
    finally:
        os.chdir(cwd)


def f5(out: Path) -> int:
    out.write_text("", encoding="utf-8")
    lines = []
    with recording(out) as recorder:
        for change in (None, "c1", "c2"):
            recorder.case = f"F5:{change or 'cold'}"
            found = _f5_run(change)
            lines.append(
                f"{recorder.case} {found.result.outcome} {found.certificate.verification_status}"
            )
    print(f"SUMMARY f5 {out.name}: " + "; ".join(lines))
    return 0


def report(paths: Sequence[Path]) -> int:
    rows = [json.loads(line) for p in paths for line in p.read_text("utf-8").splitlines() if line]
    errors = [r for r in rows if "error" in r]
    unclaimed = [r for r in rows if "unclaimed" in r]
    scanned = [r for r in rows if "support" in r]
    states: dict[str, dict[str, Any]] = {}
    for r in scanned:
        states.setdefault(r["state"], r)
    by_support = Counter(r["support"] for r in states.values())
    passes_by_support = Counter(r["support"] for r in scanned)
    # a witness at a pass on a production face (`openflowsheet.*`) is a STOP (§9); one on a test
    # double (a constructed face of the suites) is listed, its limitation being the double's point
    witnessed = [r for r in scanned if r["witnesses"]]
    decisive = [r for r in witnessed if r.get("face", "").startswith("openflowsheet.")]
    least = min((r["least"] for r in states.values() if r["least"] is not None), default=None)
    seen: set[tuple[str, str]] = set()
    for r in witnessed:
        if (r["state"], r["test"]) in seen:
            continue
        seen.add((r["state"], r["test"]))
        print(
            f"WITNESS {'decisive' if r in decisive else 'double'} {r['point']} T={r['T']!r} "
            f"P={r['P']!r} support={r['support']} face={r.get('face')} least={r['least']!r} "
            f"models={json.dumps(r['models'])} test={r['test']}"
        )
    for r in errors[:20]:
        print(f"ERROR {r['test']} {r['point']}: {r['error']}")
    ok = not decisive and not errors
    where = len({r["test"] for r in scanned})
    print(
        f"{'PASS' if ok else 'FAIL'} census: certified passes {len(scanned)} "
        f"({dict(sorted(passes_by_support.items()))} by support) in {where} "
        f"tests or runs, distinct (T, P, x) {len(states)} ({dict(sorted(by_support.items()))}), "
        f"not scanned (S > 3) {sum(1 for r in states.values() if not r['scanned'])}, witnesses: "
        f"decisive {len(decisive)}, on test doubles {len(witnessed) - len(decisive)}; least grid "
        f"tm {least!r}; unclaimed {len(unclaimed)}, errors {len(errors)}"
    )
    return 0 if ok else 1


@contextmanager
def _counted(force_v1: bool, skip: bool = True) -> Iterator[Counter[str]]:
    """The jobs' face evaluations inside each trial set, as job-by-job driving calls them: the
    points each v1 job asks for, and those of a job 2 that ran (from its outcome: one that
    lockstep evaluated and dropped does not count); job 2's share of them (`job2_evaluations`)
    and the tests where job 2 ran after an earlier job retained a witness (`job2_after_witness`).
    `skip=False` turns S off (the falsifier of A12' (i))."""
    import importlib  # noqa: PLC0415

    # by module path: `openflowsheet.phase` re-exports a function named `stability`
    stability = importlib.import_module("openflowsheet.phase.stability")
    trials = importlib.import_module("openflowsheet.phase.trials")
    counts: Counter[str] = Counter()
    run_set = stability.run_trial_set
    job_steps = trials._job_steps

    def counted_steps(*arguments: Any, **keywords: Any) -> Any:
        steps = job_steps(*arguments, **keywords)
        if keywords["held"]:
            return (yield from steps)
        n = next(steps)
        while True:
            counts["evaluations"] += 1
            values = yield n
            try:
                n = steps.send(values)
            except StopIteration as end:
                return end.value

    def counted_set(evaluator: Any, *arguments: Any, **keywords: Any) -> Any:
        if force_v1:
            keywords["trial_set"] = trials.TRIAL_SET_V1
        if not skip:
            keywords["skip"] = False
        run = run_set(evaluator, *arguments, **keywords)
        counts["tests"] += 1
        counts["skipped"] += bool(run.skipped)
        ideal = [j for j, o in enumerate(run.outcomes) if o.trial.startswith(trials.IDEAL_VAPOUR)]
        counts["job2"] += bool(ideal)
        for job in ideal:  # `evaluation`: the last answered iterate's index, or a refused one's
            counts["job2_evaluations"] += run.outcomes[job].evaluation + 1
            counts["evaluations"] += run.outcomes[job].evaluation + 1
        counts["job2_after_witness"] += any(
            any(w is not None for w in run.witnesses[:j]) for j in ideal
        )
        return run

    stability.run_trial_set = counted_set
    trials._job_steps = counted_steps
    try:
        yield counts
    finally:
        stability.run_trial_set = run_set
        trials._job_steps = job_steps


def measure(force_v1: bool, skip: bool = True) -> tuple[Counter[str], str, str]:
    """F5 cold on the direct route under `_counted`: the counts, the outcome and the status."""
    with _counted(force_v1, skip) as counts:
        found = _f5_run(None)
    return counts, found.result.outcome, found.certificate.verification_status


def a12(counts: Counter[str]) -> tuple[bool, float]:
    """A12' (i) and (ii) on v2's counts: whether both hold, and job 2's mean per run."""
    mean = counts["job2_evaluations"] / counts["job2"] if counts["job2"] else 0.0
    return counts["job2_after_witness"] == 0 and mean <= JOB2_EVALUATIONS, mean


def cost(skip: bool = True) -> int:
    v2, outcome2, status2 = measure(False, skip)
    v1, outcome1, status1 = measure(True)
    share = (v2["evaluations"] - v1["evaluations"]) / v1["evaluations"]
    held, mean = a12(v2)
    print(
        f"{'PASS' if held else 'FAIL'} cost (STAB1.A12', F5 direct{'' if skip else ', S off'}): "
        f"(i) tests running job 2 after a retained witness {v2['job2_after_witness']} (0); "
        f"(ii) job 2 {v2['job2_evaluations']} face evaluations in {v2['job2']} runs, mean "
        f"{mean:.2f} (<= {JOB2_EVALUATIONS}); skipped at {v2['skipped']}; information: "
        f"trial-job face evaluations v1 {v1['evaluations']} ({v1['tests']} tests; {outcome1} "
        f"{status1}), v2 {v2['evaluations']} ({v2['tests']} tests; {outcome2} {status2}), "
        f"v2 - v1 = {share:+.1%} of v1 (A12's 15 % band recorded as missed, not a criterion)"
    )
    return 0 if held else 1


def records() -> int:
    """FL1.A14's acceptance record: on F5 cold, c1 and c2, every `_bracketed` call at the drum
    and the early-union records it appends (accepted: not `not accepted`)."""
    from openflowsheet.phase import multiphase  # noqa: PLC0415

    original = multiphase._bracketed
    calls: list[tuple[str, str, list[str]]] = []
    case = ["-"]

    def bracketed(*arguments: Any, **keywords: Any) -> Any:
        log = keywords["records"] if "records" in keywords else arguments[8]
        before = len(log)
        try:
            return original(*arguments, **keywords)
        finally:
            point = keywords.get("point", arguments[6] if len(arguments) > 6 else "?")
            early = [r for r in log[before:] if r.startswith("early union")]
            calls.append((case[0], str(point), early))

    multiphase._bracketed = bracketed
    try:
        for change in (None, "c1", "c2"):
            case[0] = f"F5:{change or 'cold'}"
            _f5_run(change)
    finally:
        multiphase._bracketed = original
    drum = [c for c in calls if "drum" in c[1]]
    accepted = [c for c in drum if any("not accepted" not in r for r in c[2])]
    for name, point, early in drum:
        print(f"RECORD {name} {point}: {early}")
    ok = bool(drum) and len(accepted) == len(drum)
    print(
        f"{'PASS' if ok else 'FAIL'} records (FL1.A14): {len(calls)} `_bracketed` calls, "
        f"{len(drum)} at the drum, {len(accepted)} with an accepted early-union record"
    )
    return 0 if ok else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("collect")
    c.add_argument("out", type=Path)
    c.add_argument("pytest_args", nargs=argparse.REMAINDER)
    f = sub.add_parser("f5")
    f.add_argument("out", type=Path)
    r = sub.add_parser("report")
    r.add_argument("paths", type=Path, nargs="+")
    sub.add_parser("cost").add_argument("--no-skip", action="store_true")
    sub.add_parser("records")
    args = parser.parse_args(argv)
    if args.mode == "collect":
        rest = [a for a in args.pytest_args if a != "--"]
        return collect(args.out, rest)
    if args.mode == "f5":
        return f5(args.out)
    if args.mode == "report":
        return report(args.paths)
    if args.mode == "records":
        return records()
    return cost(skip=not args.no_skip)


if __name__ == "__main__":
    raise SystemExit(main())
