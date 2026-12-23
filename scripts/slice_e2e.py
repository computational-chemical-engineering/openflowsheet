#!/usr/bin/env python3
"""LINE07 SL-19: the slice's end-to-end harness, S-1 to S-8 (`docs/derivations/LINE07-slice.md` §5).

    PYTHONPATH=src python scripts/slice_e2e.py --work <dir>

Prints one line per check, `S-n PASS|FAIL <key numbers>`, then `SUMMARY slice_e2e PASS|FAIL <n>/8`
(exit 0 iff every check that ran passed: all eight on a full run), and writes the full detail to
`<work>/slice_e2e.json`. It asserts the registered criteria and decides none of them; the readings
it takes where a criterion leaves room are DECISION SL19-2 to SL19-9 in `docs/F8_DECISIONS.md`
(section SL-19). It never edits the tree (one exception: `--case w3-seider-vcm` appends its §9
ledger row under `evidence/W3/`): the wheel is built from a `git archive` of HEAD in `<work>`,
every project, bundle and scratch file is under `<work>`, and every subprocess runs from a
directory outside the tree (the test selections of S-3 and S-7 run in the tree with the bytecode
and cache writers off).

Two trees are exercised, both with the interpreter that runs this script: the *wheel* (D-S8:
`pip wheel --no-deps` of the archive, `pip install --no-deps --target <work>/site`,
`PYTHONPATH=<work>/site`, an assertion that `openflowsheet.__file__` lies under it) and the
*checkout* (`PYTHONPATH=<root>/src`). S-1, S-2 and S-5 run on the wheel; S-5 runs both directions.
Operations go through the installed CLI's `api` command (the operations table's public surface)
wherever one reaches the datum; a datum no public operation exposes is read by a *worker*, this
script run again in the same tree (`--worker`), and each check records which it used.

`--case x08-decanter` runs X08 registration §4's case instead (X08.A25): S-1 (the change set
`benchmarks/x08/changeset.json` committed and solved under `default` on the wheel, its four records
registered in the project) and S-5 (the replay of the wheel's and the checkout's bundles in both
directions), then `SUMMARY slice_e2e x08-decanter PASS|FAIL <n>/2`. `--case w3-seider-vcm` runs the
Seider VCM case (`docs/derivations/W3-seider-vcm-registration.md` §9, VCM.A18) the same way: S-1 is
the change set `benchmarks/w3/changeset.json` solved under `default` on the wheel by a worker (the
CLI's `api` entry in-process, its run graded by `scripts/w3/vcm_grade.py`), S-5 the replay; A18 is
S-5's verdict, and the run's §9 ledger row is appended to `evidence/W3/<head>/ledger.jsonl`, the
one file the harness writes in the tree. S-1 passes iff the outcome is `verified`.
This module imports nothing of `openflowsheet` at the top level (the workers import it lazily, in
the tree under test), so `tests/test_sl19_slice_e2e.py` can load it without a run.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"
CHECK_IDS: Final = tuple(f"S-{n}" for n in range(1, 9))
#: The thread pins every run is written and replayed under (as `corpus_identity.pinned_threads`):
#: unset is unknown, and unknown is never an exact replay.
THREAD_PINS: Final = {
    "OPENBLAS_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
}
WATER_SHA: Final = "5cfda8d64d7a089ef9288f56ab310964d2c32a7518c92ae54f126e90c6117f86"
METHOD, DEFINITION = "composed.iapws95-v1", "mat-v1"
UNITS: Final = ("std.feed", "std.turbine", "std.sink")
#: `docs/derivations/FB04-registration.md` §4, the registered tolerances of SL-01 (DECISION SL19-2).
TOLERANCES: Final = {"beta": 1e-10, "h": 1e-5, "T": 3e-9, "W_rel": 1e-9}
#: The slice's defaults (§5 S-2), reported beside the registered ones.
SLICE_DEFAULTS: Final = {"beta": 1e-9, "h_rel": 1e-9, "T": 3e-9, "W_rel": 1e-9}
#: ADR 0068 A5: the refusal of `get_stream_table(transport=True)` on a v2 run, and FB-04's rows.
TRANSPORT_MESSAGE: Final = "construct_unavailable(stream_table:transport, unassigned)"
STREAM_ROWS: Final = ("S1", "S2")
S6_SOURCE: Final = "user.s05"
#: `--case`: a registered case on the public route, S-1 and S-5 only (X08 registration §4,
#: "VERIFIED route"; O3: a selection in this script, not a second script).
CASES: Final = ("x08-decanter", "w3-seider-vcm")
CASE_CHECK_IDS: Final = ("S-1", "S-5")
X08: Final = ROOT / "benchmarks/x08"
#: The four X08 records the case locks (W, H, HO, the `pr_kij` set), registered in each project.
X08_RECORDS: Final = (
    "765dbd4e508162dc9092b6ef5900aa1356da6a6faac4e20fe568a5ef6f6ebaa2",
    "6c56a69a486fa8dd1286da8d39b22541fcc90bdb014da41a410e57001e5c3989",
    "d904f1656dd3802431beb701700a1e4c5385bf3dbb5d4bdf648415c0250310b8",
    "4b1ea5b21e15e47c9649db4e9332d42622289690b2e4cbb8198792c2ba34bf76",
)
#: X08 registration §5 class S: amounts within 1e-8 relative + DN_DH × τ_E (mol/J).
X08_DN_DH: Final = 3.2e-5
W3: Final = ROOT / "benchmarks/w3"
RECORD_FORMAT: Final = "record-v2-json"
#: S-5's two directions (reading tree <- writing tree) and the public verdict of an exact one.
S5_DIRECTIONS: Final = ("checkout->wheel", "wheel->checkout")
EXACT_REPLAY: Final = ("exact_replay", "MATCH", [], True)


class CheckError(Exception):
    """A criterion that does not hold: the message is the line's key numbers."""


@dataclass
class Outcome:
    """One S-n: its verdict, the one line of key numbers, the detail, the surfaces it used."""

    check: str
    passed: bool
    line: str
    detail: dict[str, Any] = field(default_factory=dict)
    surfaces: list[str] = field(default_factory=list)


def format_line(check: str, passed: bool, text: str) -> str:
    """`S-n PASS|FAIL <key numbers>`, on one line."""
    return f"{check} {'PASS' if passed else 'FAIL'} {' '.join(text.split())}"


def format_case_summary(case: str, passed: Sequence[bool]) -> str:
    """`SUMMARY slice_e2e <case> PASS|FAIL <n>/2`: PASS only when S-1 and S-5 ran and passed."""
    count = sum(bool(p) for p in passed)
    verdict = "PASS" if count == len(CASE_CHECK_IDS) == len(passed) else "FAIL"
    return f"SUMMARY slice_e2e {case} {verdict} {count}/{len(CASE_CHECK_IDS)}"


def format_summary(passed: Sequence[bool]) -> str:
    """`SUMMARY slice_e2e PASS|FAIL <n>/8`: PASS only when all eight were run and passed."""
    count = sum(bool(p) for p in passed)
    verdict = "PASS" if count == len(CHECK_IDS) == len(passed) else "FAIL"
    return f"SUMMARY slice_e2e {verdict} {count}/{len(CHECK_IDS)}"


def parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="slice_e2e", description=__doc__.split("\n")[0])
    parser.add_argument(
        "--work", type=Path, default=None, help="scratch directory (default: a fresh temp dir)"
    )
    parser.add_argument(
        "--only",
        default=None,
        help="development: run only these checks (S-1,S-5,...); the summary is then FAIL n/8",
    )
    parser.add_argument(
        "--site",
        type=Path,
        default=None,
        help="development only: use this installed tree instead of building the wheel "
        "(the run is then not D-S8 evidence, and says so)",
    )
    parser.add_argument(
        "--case",
        choices=CASES,
        default=None,
        help="a registered case instead of FB-04: its S-1 (public route on the wheel) and S-5 "
        "(replay both directions); the summary is then of those two",
    )
    parser.add_argument("--worker", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--payload", default="{}", help=argparse.SUPPRESS)
    arguments = parser.parse_args(argv)
    if arguments.only is not None:
        chosen = [item.strip() for item in arguments.only.split(",") if item.strip()]
        unknown = [item for item in chosen if item not in CHECK_IDS]
        if unknown:
            parser.error(f"unknown check(s) {unknown}; choose from {', '.join(CHECK_IDS)}")
        arguments.only = chosen
    if arguments.case is not None and arguments.only is not None:
        parser.error("--case runs its own checks (S-1, S-5); --only does not apply")
    return arguments


# -- subprocess plumbing -----------------------------------------------------------------------


def _environment(pythonpath: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    env.update(THREAD_PINS)
    env["PYTHONPATH"] = pythonpath
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(
    command: Sequence[str], env: Mapping[str, str], cwd: Path, timeout: float = 1800.0
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(command),
        env=dict(env),
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _json_tail(text: str) -> Any:
    """The JSON document a command printed: its whole stdout, else its last line that parses."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for line in reversed(text.strip().splitlines()):
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue
    raise CheckError(f"no JSON in the output: {text[-300:]!r}")


@dataclass
class Tree:
    """One importable `openflowsheet` (the wheel's or the checkout's) and the way to run it."""

    label: str
    pythonpath: str
    expected_under: Path
    cwd: Path
    work: Path
    script: Path
    calls: int = 0

    def env(self) -> dict[str, str]:
        return _environment(self.pythonpath)

    def import_location(self) -> str:
        """`openflowsheet.__file__` as the tree's interpreter sees it, asserted under the tree."""
        done = _run(
            [sys.executable, "-c", "import openflowsheet; print(openflowsheet.__file__)"],
            self.env(),
            self.cwd,
        )
        if done.returncode != 0:
            raise CheckError(f"{self.label}: openflowsheet does not import: {done.stderr[-300:]}")
        found = Path(done.stdout.strip()).resolve()
        if not found.is_relative_to(self.expected_under.resolve()):
            raise CheckError(
                f"{self.label}: openflowsheet.__file__ {found} not under {self.expected_under}"
            )
        return str(found)

    def cli(
        self, project: Path, operation: str, request: Mapping[str, Any]
    ) -> tuple[int, dict[str, Any]]:
        """One operation through `openflowsheet api` (the console script's `main`); the exit code
        and the response (or the error document) it printed."""
        self.calls += 1
        file = self.work / "requests" / f"{self.label}-{self.calls:04d}-{operation}.json"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(request), encoding="utf-8")
        done = _run(
            [
                sys.executable,
                "-m",
                "openflowsheet.application.cli",
                "api",
                operation,
                "--project",
                str(project),
                "--json-file",
                str(file),
            ],
            self.env(),
            self.cwd,
        )
        return done.returncode, _json_tail(done.stdout)

    def ok(self, project: Path, operation: str, request: Mapping[str, Any]) -> dict[str, Any]:
        code, document = self.cli(project, operation, request)
        if code != 0:
            raise CheckError(f"{operation} exited {code}: {json.dumps(document)[:300]}")
        return document

    def init(self, project: Path, project_id: str) -> None:
        done = _run(
            [
                sys.executable,
                "-m",
                "openflowsheet.application.cli",
                "project",
                "init",
                str(project),
                "--project-id",
                project_id,
            ],
            self.env(),
            self.cwd,
        )
        if done.returncode != 0:
            raise CheckError(f"project init failed: {done.stderr[-300:]}")

    def worker(self, name: str, **payload: Any) -> dict[str, Any]:
        done = _run(
            [
                sys.executable,
                str(self.script),
                "--worker",
                name,
                "--payload",
                json.dumps({**payload, "root": str(ROOT)}),
            ],
            self.env(),
            self.cwd,
        )
        if done.returncode != 0:
            raise CheckError(f"worker {name} failed: {(done.stderr or done.stdout)[-600:]}")
        marker = [line for line in done.stdout.splitlines() if line.startswith("WORKER ")]
        if not marker:
            raise CheckError(f"worker {name} printed no result: {done.stdout[-300:]}")
        result: dict[str, Any] = json.loads(marker[-1][len("WORKER ") :])
        if (
            not Path(result["openflowsheet"])
            .resolve()
            .is_relative_to(self.expected_under.resolve())
        ):
            raise CheckError(
                f"worker {name} imported {result['openflowsheet']}, not {self.expected_under}"
            )
        return result


# -- the change set and its variants -------------------------------------------------------------


def change_set() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "changeset.json").read_text(encoding="utf-8"))
    return document


def commit_documents(
    tree: Tree, project: Path, documents: Mapping[str, Any], revision_id: str
) -> Any:
    """One change set (one `commit_change`) that sets each top-level member of `documents`."""
    edits = [
        {"operation": "set", "path": [key], "value": value} for key, value in documents.items()
    ]
    return tree.cli(
        project,
        "commit_change",
        {
            "edits": edits,
            "expected_revision": None,
            "new_revision_id": revision_id,
            "idempotency_key": f"e2e-{revision_id}",
        },
    )


def fb04_documents() -> dict[str, Any]:
    import copy

    return {e["path"][0]: copy.deepcopy(e["value"]) for e in change_set()["edits"]}


def _multicomponent(document: dict[str, Any]) -> None:
    n2 = "f4c0b8ee96930d1a31e8ed1a18369bc2e465d2b0128823fd16e3c13065247fce"  # s07's N2 record
    document["component_set"]["components"].append({"id": "N2", "record": n2})
    document["materials"]["definitions"][0]["substreams"][0]["components"].append("N2")
    second = json.loads(json.dumps(document["specifications"][0]))
    second.update(id="n_n2", target={"variable": "S1@mixed~n[N2]"}, value=1)
    document["specifications"].append(second)


def _dormant(document: dict[str, Any]) -> None:
    document["specifications"][0]["value"] = 0


def _work(document: dict[str, Any]) -> None:
    document["connections"].append(
        {
            "id": "W1",
            "kind": "energy",
            "from": {"instance": "sink", "port": "work"},
            "to": {"instance": "turbine", "port": "work"},
            "definition": "work-v1",
        }
    )


def _ntp(document: dict[str, Any]) -> None:
    for connection in document["connections"]:
        connection["definition"] = "nTP-v1"


def _expression(document: dict[str, Any]) -> None:
    document["reaction_sets"] = [
        {"id": "rs", "reactions": [], "kinetics": {"kind": "expression", "version": "1.0.0"}}
    ]


#: §12.5.3's four refusal rows: the change to FB-04, the path (`step 2`: refused at `solve`'s
#: validation, no job; `run`: one failed job), the strings. The dormant variant left the table
#: (DECISION LINE07-X08-R3-S8): it runs `completed` since X08-R3, and `check_s8` checks that.
S8_ROWS: Final[dict[str, tuple[Callable[[dict[str, Any]], None], str, tuple[str, ...]]]] = {
    # `construct_unavailable(flash:multicomponent, F5-WO2)` from `_topology` until F5-WO2a lifted
    # the C > 1 guard; its method composes no second component (DECISION F5-WO2a-2).
    "two-component feed": (
        _multicomponent,
        "run",
        ("records_not_delegable(composed.iapws95-v1, mixed)",),
    ),
    "connected work port": (_work, "step 2", ("port_unsupported(sink, work)",)),
    "std.turbine on nTP-v1": (
        _ntp,
        "step 2",
        (
            "thermal_coordinate_mismatch(nTP-v1)",
            "definition_incompatible(S1, turbine.inlet)",
            "definition_incompatible(S2, turbine.outlet)",
            "capability_missing(std.turbine, composed.iapws95-v1, conn:nTP-v1)",
        ),
    ),
    "an expression": (_expression, "step 2", ("construct_unavailable(expression:rs, F6-WO3)",)),
}


# -- shared reading of a bundle ------------------------------------------------------------------


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def bundle_of(project: Path, job_id: str) -> Path:
    return project / "jobs" / job_id / "bundle"


def solve_fb04(tree: Tree, project: Path) -> tuple[dict[str, Any], Path]:
    """FB-04's change set committed from an empty project and `solve` under `default`."""
    committed = tree.ok(project, "commit_change", change_set())
    if committed["status"] != "committed":
        raise CheckError(f"the change set ended {committed['status']}")
    run = tree.ok(
        project, "solve", {"revision_id": committed["revision_id"], "policy_id": "default"}
    )
    return run, bundle_of(project, run["job_id"])


def state_hashes(directory: Path) -> dict[str, list[str]]:
    """Every `state_sha256` in a bundle's artifacts, by artifact name."""
    found: dict[str, list[str]] = {}

    def walk(node: Any, sink: list[str]) -> None:
        if isinstance(node, Mapping):
            for key, value in node.items():
                if key == "state_sha256" and isinstance(value, str):
                    sink.append(value)
                else:
                    walk(value, sink)
        elif isinstance(node, list):
            for item in node:
                walk(item, sink)

    for path in sorted((directory / "artifacts").glob("*.json")):
        sink: list[str] = []
        walk(read_json(path), sink)
        if sink:
            found[path.name] = sink
    return found


# -- S-1 to S-8 ----------------------------------------------------------------------------------


def check_s1(wheel: Tree, work: Path) -> Outcome:
    project = work / "projects" / "wheel"
    wheel.init(project, "e2e-wheel")
    committed = wheel.ok(project, "commit_change", change_set())
    (validation,) = committed["validation"]["checks"]
    revisions = wheel.ok(project, "list_revisions", {})["items"]
    admitted = {}
    for unit in UNITS:
        answer = wheel.ok(
            project,
            "check_admission",
            {
                "sides": {
                    "unit": unit,
                    "sides": {"main": {"method": METHOD, "definition": DEFINITION}},
                }
            },
        )
        (pair,) = answer["pairs"]
        admitted[unit] = (answer["admitted"], pair["method"], pair["definition"], pair["refusal"])
    internal = wheel.worker("admission")
    problems = []
    if committed["status"] != "committed" or len(revisions) != 1:
        problems.append(f"status {committed['status']}, {len(revisions)} revisions")
    if validation["result"] != "PASS" or "admitted by the v2 compiler" not in validation["message"]:
        problems.append(f"validation {validation['result']} {validation['message'][:80]}")
    if (internal["outcome"], internal["refusals"]) != ("compiled", 0):
        problems.append(f"admission {internal['outcome']} with {internal['refusals']} refusals")
    for unit, (ok, method, definition, refusal) in admitted.items():
        if not ok or (method, definition) != (METHOD, DEFINITION) or refusal is not None:
            problems.append(f"{unit} not admitted: {ok} {method} {definition} {refusal}")
    text = (
        f"outcome {internal['outcome']} refusals {internal['refusals']}; "
        f"{len(revisions)} revision, 1 change set; admitted on main with {METHOD}/{DEFINITION}: "
        f"{', '.join(u for u, a in admitted.items() if a[0])}"
    )
    return Outcome(
        "S-1",
        not problems,
        text if not problems else f"{'; '.join(problems)} | {text}",
        {"commit": committed["validation"], "admission": admitted, "internal": internal},
        [
            "public: wheel CLI api commit_change, list_revisions, check_admission (sides form)",
            "internal: v2_admission outcome and refusal count (no public operation returns them)",
        ],
    )


def check_s2(wheel: Tree, work: Path) -> tuple[Outcome, dict[str, Any]]:
    project = work / "projects" / "wheel"
    run = wheel.ok(project, "solve", {"revision_id": "fb04-r1", "policy_id": "default"})
    if run["job_status"] != "completed":
        error = run.get("error") or {}
        log = [
            line
            for line in (error.get("message"), (error.get("detail") or {}).get("exception"))
            if line
        ]
        text = (
            f"the installed wheel's run is {run['job_status']} {run['solve_path']}, "
            f"error {error.get('code')} {' '.join(log)}; no bundle, no outlet to compare"
        )
        outcome = Outcome("S-2", False, text, {"run": run}, ["public: wheel CLI api solve"])
        return outcome, {"run": run, "bundle": None, "project": project}
    bundle = bundle_of(project, run["job_id"])
    certificate = read_json(bundle / "artifacts" / "solution-certificate.json")
    state = read_json(bundle / "artifacts" / "solution-state.json")["variables"]
    reference = read_json(FB04 / "reference.json")
    outlet = wheel.worker("outlet", bundle=str(bundle))
    ref = {
        "beta": Decimal(reference["outlet"]["beta_VAPOR"]),
        "h": Decimal(reference["outlet"]["h_mass_elemental"]),
        "T": Decimal(reference["outlet"]["T"]),
        "W": Decimal(reference["W"]),
    }
    found = {
        "beta": abs(float(Decimal(outlet["beta"]) - ref["beta"])),
        "h": abs(float(Decimal(state["S2~h"]) - ref["h"])),
        "T": abs(float(Decimal(outlet["T"]) - ref["T"])),
        "W_rel": abs(float((Decimal(state["turbine~W[work]"]) - ref["W"]) / ref["W"])),
    }
    found["h_rel"] = found["h"] / abs(float(ref["h"]))
    checks = {c["id"]: c for c in certificate["checks"]}
    bad = sorted(
        c["id"] for c in certificate["checks"] if c["result"] not in ("pass", "not_applicable")
    )
    prefixes = (
        "residual.",
        "state_point.",
        "material_balance.",
        "energy_balance.",
        "phase_admissibility.turbine#",
        "stream_point.",
        "bounds_and_domain.turbine.",
    )
    missing = [
        p
        for p in prefixes
        if not any(i.startswith(p) and c["result"] == "pass" for i, c in checks.items())
    ]
    regularity = certificate["regularity"]["status"]
    energy = checks["energy_balance.turbine"]
    points = {
        p["point_id"]: (sorted(p["labels"]), p["phase_stability"]["claim_level"])
        for p in certificate["phase_report"]["points"]
    }
    expected_points = {
        "feed#feed": (["VAPOR"], "exact"),
        "turbine#in": (["VAPOR"], "exact"),
        "turbine#isen": (["LIQUID", "VAPOR"], "exact"),
    }
    problems = []
    head = (run["job_status"], run["solve_path"], run["policy_id"], run["verification_status"])
    if head != ("completed", "v2_compiled", "F6-compiled-v1", "VERIFIED"):
        problems.append(f"run {head}")
    if bad or missing or regularity != "NO_RANK_LOSS_DETECTED":
        problems.append(f"checks not pass {bad}, missing {missing}, regularity {regularity}")
    if points != expected_points:
        problems.append(f"phase_report {points}")
    if tuple(outlet["signature"]) != ("VAPOR", "LIQUID"):
        problems.append(f"outlet signature {outlet['signature']}")
    if not outlet["state_equals_bundle"]:
        problems.append("the worker's state is not the bundle's")
    if not (
        found["beta"] <= TOLERANCES["beta"]
        and found["h"] <= TOLERANCES["h"]
        and found["T"] <= TOLERANCES["T"]
        and found["W_rel"] <= TOLERANCES["W_rel"]
    ):
        problems.append(f"outlet outside the registered tolerances {TOLERANCES}")
    if not abs(energy["value"]) <= energy["tolerance"]:
        problems.append("energy residual above tau_E")
    text = (
        f"{head[0]} {head[1]} {head[2]} {head[3]}; {len(certificate['checks'])} checks, none "
        f"failing; "
        f"phase_report feed/in VAPOR, isen VAPOR+LIQUID, claim exact; outlet two-phase "
        f"beta {outlet['beta']!r} (|d| {found['beta']:.2e}) h {state['S2~h']!r} (|d| "
        f"{found['h']:.2e} J/kg) "
        f"T {outlet['T']!r} (|d| {found['T']:.2e} K) W {state['turbine~W[work]']!r} "
        f"(rel {found['W_rel']:.2e}); energy {energy['value']:.2e} <= tau_E "
        f"{energy['tolerance']:.4e}"
    )
    defaults = {
        "beta": found["beta"] <= SLICE_DEFAULTS["beta"],
        "h_rel": found["h_rel"] <= SLICE_DEFAULTS["h_rel"],
        "T": found["T"] <= SLICE_DEFAULTS["T"],
        "W_rel": found["W_rel"] <= SLICE_DEFAULTS["W_rel"],
    }
    detail = {
        "run": run,
        "found": found,
        "registered_tolerances": TOLERANCES,
        "slice_defaults_met": defaults,
        "outlet": outlet,
        "energy_check": energy,
        "bundle": str(bundle),
    }
    outcome = Outcome(
        "S-2",
        not problems,
        text if not problems else f"{'; '.join(problems)} | {text}",
        detail,
        [
            "public: wheel CLI api solve (policy default)",
            "read from the project's bundle directory: solution-certificate.json, "
            "solution-state.json",
            "internal: outlet T and beta (a worker re-solves the bundle's revision; no public "
            "operation returns the outlet stream point)",
        ],
    )
    return outcome, {"run": run, "bundle": bundle, "project": project}


def check_s3(work: Path) -> Outcome:
    env = _environment(f"{ROOT / 'src'}{os.pathsep}{ROOT}")
    done = _run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            "--tb=short",
            "tests/f6/test_std_turbine.py",
            "-k",
            "g3_f",
        ],
        env,
        ROOT,
    )
    passed, failed = _pytest_counts(done.stdout)
    (work / "logs").mkdir(exist_ok=True)
    (work / "logs" / "s3-pytest.log").write_text(done.stdout + done.stderr, encoding="utf-8")
    ok = done.returncode == 0 and failed == 0 and passed >= 1
    return Outcome(
        "S-3",
        ok,
        f"tests/f6/test_std_turbine.py -k g3_f (SL-15's perturbed-start test): {passed} passed, "
        f"{failed} failed",
        {"returncode": done.returncode, "tail": done.stdout[-600:]},
        ["test level: pytest of the perturbed-start test (P_O = P_I)"],
    )


def _pytest_counts(output: str) -> tuple[int, int]:
    passed = sum(int(m) for m in re.findall(r"(\d+) passed", output))
    failed = sum(int(m) for m in re.findall(r"(\d+) (?:failed|error)", output))
    return passed, failed


def check_s4(checkout: Tree, work: Path) -> tuple[Outcome, dict[str, Any]]:
    project = work / "projects" / "checkout"
    checkout.init(project, "e2e-checkout")
    run, bundle = solve_fb04(checkout, project)
    result = checkout.worker(
        "native", bundle=str(bundle), project=str(project), work=str(work / "s4")
    )
    problems = [name for name in result["problems"]]
    ok = run["job_status"] == "completed" and run["solve_path"] == "v2_compiled" and not problems
    text = (
        f"bundle_format {result['bundle_format']}; verify_bundle ok={result['integrity_ok']}; "
        f"data-lock sha == data_lock_sha256 {result['data_lock_ok']}; registry-snapshot sha == "
        f"snapshot_sha256 {result['snapshot_ok']}; validation entries "
        f"{result['validation_entries']} == "
        f"entries_read {result['entries_read']}; extensions_used {len(result['extensions_used'])} "
        f"rows == "
        f"derived {result['extensions_derived_equal']}; rerun usage {result['rerun_usage']} "
        f"== write usage {result['write_usage_equal']}, subset of extensions_used "
        f"{result['subset']}"
    )
    return (
        Outcome(
            "S-4",
            ok,
            text if ok else f"{problems} | {text}",
            {"worker": result, "run": run, "bundle": str(bundle)},
            [
                "public: checkout CLI api solve",
                "internal: bundle_v2.verify_bundle, entries_read, the registry's derived "
                "extensions_used and the rerun session's own usage record (not exposed by any "
                "operation)",
            ],
        ),
        {"run": run, "bundle": bundle, "project": project},
    )


def check_s5(
    wheel: Tree, checkout: Tree, wheel_run: dict[str, Any], checkout_run: dict[str, Any], work: Path
) -> Outcome:
    directions = {}
    problems = []
    for name, reader, source in zip(
        S5_DIRECTIONS, (wheel, checkout), (checkout_run, wheel_run), strict=True
    ):
        if source["bundle"] is None:
            problems.append(f"{name}: no bundle written by the {name.split('->')[0]} (S-2 failed)")
            continue
        scratch = work / "s5" / name.replace(">", "")
        scratch.mkdir(parents=True, exist_ok=True)
        probe_project = work / "projects" / f"s5-{reader.label}"
        if not probe_project.exists():
            reader.init(probe_project, f"e2e-s5-{reader.label}")
        code, public = reader.cli(
            probe_project,
            "reproduce",
            {"bundle_path": str(source["bundle"]), "policy": {"rerun": True}},
        )
        if code != 0:
            problems.append(f"{name}: reproduce exited {code}: {json.dumps(public)[:300]}")
            directions[name] = {"public": public}
            continue
        try:
            internal = reader.worker(
                "reproduce",
                bundle=str(source["bundle"]),
                project=str(probe_project),
                scratch=str(scratch),
            )
        except CheckError as error:
            problems.append(f"{name}: {str(error)[:300]}")
            internal = {"equal": {}, "problems": [str(error)]}
        directions[name] = {
            "public": {
                k: public[k]
                for k in ("mode", "verdict", "differences", "bitwise_floats", "reasons")
            },
            "internal": internal,
        }
        if _public_verdict(public) != EXACT_REPLAY:
            problems.append(
                f"{name}: public {public['mode']} {public['verdict']} {public['differences']}"
            )
        if internal["problems"]:
            problems.append(f"{name}: {internal['problems']}")
    text = "; ".join(
        f"{name}: {d['public']['mode']} {d['public']['verdict']}, "
        f"{len(d['public']['differences'])} differences, bitwise floats "
        f"{d['public']['bitwise_floats']}, "
        f"structural/R0/state sha equal {d['internal']['equal']}"
        for name, d in directions.items()
        if "internal" in d
    )
    return Outcome(
        "S-5",
        not problems,
        text if not problems else f"{problems} | {text}",
        directions,
        [
            "public: api reproduce (rerun true) through the reading tree's CLI",
            "internal: reproduce_bundle's rerun manifest hashes and the rerun bundle's "
            "state_sha256 values",
        ],
    )


def _public_verdict(public: Mapping[str, Any]) -> tuple[Any, ...]:
    return (public["mode"], public["verdict"], public["differences"], public["bitwise_floats"])


def a18_verdict(directions: Mapping[str, Any]) -> str:
    """VCM.A18 from S-5's directions: `identical` only if both were replayed and each is an exact
    public MATCH with its rerun's structural, R0 and state hashes equal; else `differs`."""

    def identical(direction: Mapping[str, Any] | None) -> bool:
        if direction is None or "internal" not in direction:
            return False
        internal = direction["internal"]
        return (
            _public_verdict(direction["public"]) == EXACT_REPLAY
            and bool(internal["equal"])
            and all(internal["equal"].values())
            and not internal["problems"]
        )

    both = all(identical(directions.get(name)) for name in S5_DIRECTIONS)
    return "identical" if both else "differs"


def check_s6(checkout: Tree, base_run: dict[str, Any], s2: dict[str, Any], work: Path) -> Outcome:
    project = work / "projects" / "s6-writing"
    checkout.init(project, "e2e-s6")
    water = checkout.ok(project, "get_record", {"record_sha256": WATER_SHA})["record"]
    imported = json.loads(json.dumps(water).replace("legacy.s05", S6_SOURCE))
    del imported["legacy"]
    registered = checkout.ok(project, "register_record", {"record": imported})["results"][0]
    sha = registered["record_sha256"]
    assessed = checkout.ok(
        project,
        "assess_rights",
        {
            "source_id": S6_SOURCE,
            "record_sha256": sha,
            "scope": "source",
            "assessment": "unknown",
            "basis": "SL-19 S-6: the s05 water payload re-imported under a project source",
        },
    )
    written = checkout.worker(
        "s6write",
        project=str(project),
        revision=str(base_run["bundle"] / "artifacts" / "revision.json"),
        record=sha,
        out=str(work / "s6" / "bundle"),
    )
    bundle = Path(written["bundle"])
    empty = work / "projects" / "s6-without"
    checkout.init(empty, "e2e-s6-without")
    request = {"bundle_path": str(bundle), "policy": {"rerun": True}}
    without = checkout.ok(empty, "reproduce", request)
    within = checkout.ok(project, "reproduce", request)
    problems = []
    against = s2["bundle"]
    if against is None:
        problems.append("S-2's run did not complete; R0 compared with the checkout's run instead")
        against = base_run["bundle"]
    compared = checkout.worker("r0compare", a=str(against), b=str(bundle))
    if not written["referenced"] or written["embedded"]:
        problems.append(f"record not referenced: embedded {written['embedded']}")
    if (without["mode"], without["verdict"], without["reasons"]) != (
        "inspected_archived_results",
        "NOT_RUN",
        [f"data_unavailable({sha})"],
    ):
        problems.append(f"without: {without['mode']} {without['verdict']} {without['reasons']}")
    if (within["mode"], within["verdict"], within["differences"]) != ("exact_replay", "MATCH", []):
        problems.append(f"within: {within['mode']} {within['verdict']} {within['reasons']}")
    if not compared["certificate_r0_equal"] or not compared["data_lock_differs"]:
        problems.append(f"R0/lock: {compared}")
    text = (
        f"record {sha[:12]} under source {S6_SOURCE} assessed "
        f"{assessed['effective']['assessment']}, "
        f"referenced not embedded; without: {without['mode']} {without['verdict']} "
        f"{without['reasons']}; "
        f"writing project: {within['mode']} {within['verdict']}; certificate R0 equal to S-2's "
        f"{compared['certificate_r0_equal']} (artifact_r0 {compared['artifact_r0_equal']}), "
        f"data_lock_sha256 differs {compared['data_lock_differs']}"
    )
    return Outcome(
        "S-6",
        not problems,
        text if not problems else f"{problems} | {text}",
        {
            "record": sha,
            "written": written,
            "without": without,
            "within": within,
            "compare": compared,
        },
        [
            "public: api get_record, register_record, assess_rights, reproduce",
            "internal: the run itself (run_v2_compiled_session): the public `solve` refuses a "
            "project-imported component, which the validation context does not know (DECISION "
            "SL19-5)",
        ],
    )


def check_s7(work: Path) -> Outcome:
    env = _environment(f"{ROOT / 'src'}{os.pathsep}{ROOT}")
    logs = work / "logs"
    logs.mkdir(exist_ok=True)
    f0 = _run(
        [sys.executable, "scripts/corpus_identity.py", "--check", "--log", str(logs / "f0.log")],
        env,
        ROOT,
    )
    (logs / "s7-f0.out").write_text(f0.stdout + f0.stderr, encoding="utf-8")
    summary = [line for line in f0.stdout.splitlines() if line.startswith("F0 ")]
    measures = re.findall(r"M\d+ (\d+)/(\d+)", summary[-1]) if summary else []
    f0_ok = (
        f0.returncode == 0
        and bool(summary)
        and summary[-1].startswith("F0 PASS")
        and len(measures) == 9
    )
    selections = {
        "E-F5-1": ["tests/f5/test_dispatch.py", "-k", "e_f5_1"],
        "E-F8-1": ["tests/test_f8_replay_v2.py", "-k", "e_f8_1"],
        "E-F8-10": ["tests/test_f8_bundle_v2.py", "tests/test_f8_manifest_v2.py", "-k", "e_f8_10"],
    }
    results = {}
    for exit_id, selection in selections.items():
        done = _run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-q",
                "--tb=short",
                *selection,
            ],
            env,
            ROOT,
        )
        (logs / f"s7-{exit_id}.log").write_text(done.stdout + done.stderr, encoding="utf-8")
        results[exit_id] = (*_pytest_counts(done.stdout), done.returncode)
    tests_ok = all(
        failed == 0 and passed >= 1 and code == 0 for passed, failed, code in results.values()
    )
    text = (
        f"{summary[-1].split(' (log')[0] if summary else 'F0 no summary'}; "
        + "; ".join(f"{k} {p} passed {f} failed" for k, (p, f, _) in results.items())
        + "; surface suites not rerun (the orchestrator judges them)"
    )
    return Outcome(
        "S-7",
        f0_ok and tests_ok,
        text,
        {"f0": summary, "f0_returncode": f0.returncode, "exits": results},
        [
            "test level: scripts/corpus_identity.py --check and the pytest selections of the "
            "three exits"
        ],
    )


def stream_rows(answer: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The stream rows of a `get_stream_table` answer; none for an error document."""
    value = answer.get("value")
    rows = value.get("streams") if isinstance(value, Mapping) else None
    return list(rows) if isinstance(rows, list) else []


def stream_table_problems(
    served: tuple[int, Mapping[str, Any]],
    source: tuple[int, Mapping[str, Any]],
    refused: tuple[int, Mapping[str, Any]],
) -> list[str]:
    """ADR 0068 (amendment of 2026-12-23) on one v2 job, each argument an exit code and an answer:
    the wheel's table is served whole under `st-phase-rule-v2` for a `VERIFIED` run, its rows are
    `STREAM_ROWS`, each with a T and phases, and equal the ones the source checkout serves of the
    same job (JSON numbers compared exactly), and the two documents' `sha256` are equal;
    `transport=True` is refused `TRANSPORT_MESSAGE` with no table (A5)."""
    code, table = served
    rows = stream_rows(table)
    if code != 0 or not rows:
        return [f"get_stream_table: exit {code} {table.get('code')} {table.get('message')!r}"]
    problems = []
    value = table["value"]
    head = (value.get("evaluator", {}).get("phase_rule"), value.get("verification_status"))
    if head != ("st-phase-rule-v2", "VERIFIED") or table.get("truncated") is not False:
        problems.append(f"get_stream_table: {head}, truncated {table.get('truncated')}")
    if tuple(row.get("id") for row in rows) != STREAM_ROWS:
        problems.append(f"get_stream_table: rows {[row.get('id') for row in rows]}")
    empty = [
        row.get("id")
        for row in rows
        if not isinstance(row.get("T"), float)
        or not any(sub.get("phases") for sub in row.get("substreams", []))
    ]
    if empty:
        problems.append(f"get_stream_table: no T or no phases on {empty}")
    if source[0] != 0 or stream_rows(source[1]) != rows:
        problems.append("get_stream_table: the rows are not the ones the checkout serves")
    elif not table.get("sha256") or table["sha256"] != source[1].get("sha256"):
        problems.append("get_stream_table: the document is not the one the checkout serves")
    code, answer = refused
    detail = answer.get("detail") or {}
    if (
        code == 0
        or (answer.get("code"), answer.get("message")) != ("unsupported", TRANSPORT_MESSAGE)
        or "value" in answer
        or (detail.get("foundation"), detail.get("bundle_format"))
        != ("unassigned", "openflowsheet-bundle-v2")
    ):
        problems.append(
            f"get_stream_table transport=True: exit {code} {answer.get('code')} "
            f"{answer.get('message')!r} foundation {detail.get('foundation')} bundle_format "
            f"{detail.get('bundle_format')}"
        )
    return problems


def check_s8(checkout: Tree, s2: dict[str, Any], work: Path) -> Outcome:
    rows = {}
    problems = []
    for name, (change, path, strings) in S8_ROWS.items():
        project = work / "projects" / f"s8-{name.replace(' ', '-').replace('.', '')}"
        checkout.init(project, "e2e-s8")
        documents = fb04_documents()
        change(documents)
        code, committed = commit_documents(checkout, project, documents, "fb04-s8")
        if code != 0 or committed.get("status") != "committed":
            problems.append(f"{name}: not committed: {code} {json.dumps(committed)[:200]}")
            continue
        code, answer = checkout.cli(
            project, "solve", {"revision_id": "fb04-s8", "policy_id": "default"}
        )
        jobs = checkout.ok(project, "list_jobs", {})["items"]
        outputs = [o.get("kind") for o in answer.get("outputs", [])]
        row: dict[str, Any] = {
            "path": path,
            "exit": code,
            "jobs": [j["status"] for j in jobs],
            "outputs": outputs,
        }
        rows[name] = row
        wrong = []
        if "internal_error" in (answer.get("code"), (answer.get("error") or {}).get("code")):
            wrong.append("internal_error")
        if any(j["status"] == "completed" for j in jobs) or "replay_bundle" in outputs:
            wrong.append("a job completed or a replay_bundle exists")
        if path == "step 2":
            fails = [
                c["message"]
                for c in answer.get("detail", {}).get("report", {}).get("checks", [])
                if c["result"] == "FAIL"
            ]
            row["fail_messages"] = fails
            if answer.get("code") != "revision_not_ready" or jobs:
                wrong.append(f"code {answer.get('code')}, {len(jobs)} jobs")
            for string in strings:
                if not any(string in message for message in fails):
                    wrong.append(f"missing {string!r}")
        else:
            error = answer.get("error") or {}
            row["error"] = {"code": error.get("code"), "message": error.get("message")}
            if len(jobs) != 1 or (answer.get("job_status"), answer.get("solve_path")) != (
                "failed",
                "v2_compiled",
            ):
                wrong.append(
                    f"{len(jobs)} jobs, {answer.get('job_status')} {answer.get('solve_path')}"
                )
            if error.get("code") != "unsupported" or error.get("message") != strings[0]:
                wrong.append(f"error {error.get('code')} {error.get('message')!r}")
        row["wrong"] = wrong
        if wrong:
            problems.append(f"{name}: {wrong}")
    # The dormant variant completes (DECISION LINE07-X08-R3-S8; equal to
    # `test_x08r3_the_dormant_variant_is_completed_not_refused`): committed, one job,
    # `completed` on `v2_compiled`, no `internal_error`.
    dormant: dict[str, Any] = {}
    project = work / "projects" / "s8-dormant-turbine-inlet"
    checkout.init(project, "e2e-s8")
    documents = fb04_documents()
    _dormant(documents)
    code, committed = commit_documents(checkout, project, documents, "fb04-s8")
    if code != 0 or committed.get("status") != "committed":
        dormant["wrong"] = [f"not committed: {code} {json.dumps(committed)[:200]}"]
    else:
        code, answer = checkout.cli(
            project, "solve", {"revision_id": "fb04-s8", "policy_id": "default"}
        )
        jobs = checkout.ok(project, "list_jobs", {})["items"]
        dormant.update(
            exit=code,
            jobs=[j["status"] for j in jobs],
            job_status=answer.get("job_status"),
            solve_path=answer.get("solve_path"),
        )
        wrong = []
        if "internal_error" in (answer.get("code"), (answer.get("error") or {}).get("code")):
            wrong.append("internal_error")
        if len(jobs) != 1 or (answer.get("job_status"), answer.get("solve_path")) != (
            "completed",
            "v2_compiled",
        ):
            wrong.append(f"{len(jobs)} jobs, {answer.get('job_status')} {answer.get('solve_path')}")
        dormant["wrong"] = wrong
    if dormant["wrong"]:
        problems.append(f"dormant turbine inlet: {dormant['wrong']}")
    # §12.4 as ADR 0068's amendment of 2026-12-23 (A1 to A5) moved it: the stream table of S-2's
    # job is served, `transport=True` is refused; no operation on a v2-compiled job ends
    # internal_error.
    job_id = s2["run"]["job_id"]
    wheel_project = s2["project"]
    table_code, table = s2["tree"].cli(wheel_project, "get_stream_table", {"job_id": job_id})
    source_code, source = checkout.cli(wheel_project, "get_stream_table", {"job_id": job_id})
    refused_code, refused = s2["tree"].cli(
        wheel_project, "get_stream_table", {"job_id": job_id, "transport": True}
    )
    table_problems = stream_table_problems(
        (table_code, table), (source_code, source), (refused_code, refused)
    )
    others = {}
    for operation, request in (
        ("get_job", {"job_id": job_id}),
        ("get_job_result", {"job_id": job_id}),
        ("list_job_events", {"job_id": job_id}),
    ):
        code, answer = s2["tree"].cli(wheel_project, operation, request)
        others[operation] = (code, answer.get("code"))
    internal = [op for op, (_, code) in others.items() if code == "internal_error"]
    if s2["bundle"] is None:
        problems.append("S-2's job did not complete (no v2 bundle for its stream table)")
    problems += table_problems
    if internal:
        problems.append(f"internal_error from {internal}")
    text = (
        "; ".join(
            f"{name} {r['path']} refused {len(S8_ROWS[name][2])} string(s)"
            if not r["wrong"]
            else f"{name} WRONG"
            for name, r in rows.items()
        )
        + (
            "; dormant turbine inlet completed v2_compiled"
            if not dormant["wrong"]
            else "; dormant turbine inlet WRONG"
        )
        + f"; get_stream_table served {len(stream_rows(table))} rows, the checkout's "
        f"{not table_problems}; transport=True {refused.get('code')} {refused.get('message')!r}; "
        f"get_job/get_job_result/list_job_events no internal_error {not internal}"
    )
    return Outcome(
        "S-8",
        not problems,
        text if not problems else f"{problems} | {text}",
        {
            "rows": rows,
            "dormant_completion": dormant,
            "stream_table": table,
            "stream_table_checkout": source,
            "stream_table_transport": refused,
            "other_operations": others,
        },
        [
            "public: checkout CLI api commit_change, solve, list_jobs; wheel CLI api "
            "get_stream_table (also transport=True; the checkout CLI's of the same job), "
            "get_job, get_job_result, list_job_events; bundle presence read from the project "
            "directory",
        ],
    )


# -- --case x08-decanter: X08 registration §4 on the public route (X08.A25) ---------------------


def x08_run(tree: Tree, work: Path, records: str) -> dict[str, Any]:
    """§4's case in an empty project of `tree`: the four records registered (`register_record`,
    the wheel ships no `benchmarks/x08`), `changeset.json` committed, `solve` under `default`;
    the public documents and the bundle."""
    project = work / "projects" / f"x08-{tree.label}"
    tree.init(project, f"e2e-x08-{tree.label}")
    registered = tree.ok(
        project,
        "register_record",
        {"file": {"format": RECORD_FORMAT, "content": records}},
    )
    committed = tree.ok(project, "commit_change", read_json(X08 / "changeset.json"))
    if committed["status"] != "committed":
        raise CheckError(f"the change set ended {committed['status']}")
    started = time.monotonic()
    solved = tree.ok(
        project, "solve", {"revision_id": committed["revision_id"], "policy_id": "default"}
    )
    wall = time.monotonic() - started
    bundle = bundle_of(project, solved["job_id"])
    return {
        "project": project,
        "registered": sorted(r["record_sha256"] for r in registered["results"]),
        "validation": committed["validation"]["status"],
        "solved": {k: solved[k] for k in ("job_status", "outcome", "verification_status")},
        "wall_seconds": round(wall, 1),
        "bundle": bundle,
    }


def x08_problems(run: Mapping[str, Any]) -> tuple[list[str], dict[str, Any]]:
    """What the public documents of one x08 run show against §4 and §6 (A22's amounts by class
    S; the four records embedded with every source `permitted`, ADR 0061 D11): the problems and
    the key numbers."""
    reference = read_json(X08 / "reference.json")["values"]["PR_DECANTER"]
    problems: list[str] = []
    if run["registered"] != sorted(X08_RECORDS):
        problems.append(f"registered {run['registered']}")
    if run["validation"] != "READY_FOR_SIMULATION":
        problems.append(f"validation {run['validation']}")
    if tuple(run["solved"].values()) != ("completed", "CONVERGED", "VERIFIED"):
        problems.append(f"solve {run['solved']}")
    artifacts = Path(run["bundle"]) / "artifacts"
    state = read_json(artifacts / "solution-state.json")
    certificate = read_json(artifacts / "solution-certificate.json")
    (energy,) = [c for c in certificate["checks"] if c["id"] == "energy_balance.decanter"]
    tau = float(energy["tolerance"])
    signatures = {p["point"]: p["signature"] for p in state["state_points"]}
    if signatures.get("decanter#drum") != "FLUID+FLUID.2+FLUID.3":
        problems.append(f"drum signature {signatures.get('decanter#drum')}")
    variables = state["variables"]
    worst = 0.0
    for port, connection in (("vapor", "V"), ("light", "L"), ("heavy", "H")):
        registered = reference["outlets"][port]
        for c in ("W", "H"):
            found, expected = (
                float(variables[f"{connection}@mixed~n[{c}]"]),
                float(registered[f"n_{c}"]),
            )
            if expected < 1e-2 * float(registered["n_total"]):
                continue  # a trace: A22's ln rule is the test's (tests/x08/test_decanter.py)
            error = abs(found - expected)
            worst = max(worst, error / expected)
            if error > 1e-8 * expected + X08_DN_DH * tau:
                problems.append(f"{port} n_{c} {found!r} (|d| {error:.2e})")
    index = read_json(artifacts / "records-index.json")["records"]
    embedded = sorted(
        e["sha256"]
        for e in index
        if e["embedded"] and all(s["assessment"] == "permitted" for s in e["sources"])
    )
    if embedded != sorted(X08_RECORDS):
        problems.append(f"embedded and permitted: {embedded}")
    numbers = {
        "verification": run["solved"]["verification_status"],
        "worst_amount_rel": worst,
        "tau_E": tau,
        "embedded": len(embedded),
        "wall_seconds": run["wall_seconds"],
    }
    return problems, numbers


def check_case_s1(wheel: Tree, run: Mapping[str, Any]) -> Outcome:
    problems, numbers = x08_problems(run)
    text = (
        f"x08-decanter on the wheel: {run['validation']}, {run['solved']['outcome']} "
        f"{numbers['verification']} in {numbers['wall_seconds']} s; drum FLUID+FLUID.2+FLUID.3; "
        f"worst amount error {numbers['worst_amount_rel']:.2e} relative (tau_E "
        f"{numbers['tau_E']:.3g} W); {numbers['embedded']}/4 records embedded, permitted"
    )
    return Outcome(
        "S-1",
        not problems,
        text if not problems else f"{'; '.join(problems)} | {text}",
        {"run": {k: str(v) for k, v in run.items()}, "numbers": numbers},
        [
            "public: wheel CLI api register_record, commit_change, solve (default); the "
            "bundle's solution-state, certificate and records-index read from the project",
        ],
    )


def run_case(case: str, wheel: Tree, checkout: Tree, work: Path, head: str) -> list[Outcome]:
    """`--case x08-decanter`: S-1 on the wheel's run; S-5 on both runs' bundles (the checkout's
    run is S-5's second source, its problems S-5's). `--case w3-seider-vcm`: `w3_case`."""
    if case == "w3-seider-vcm":
        return w3_case(wheel, checkout, work, head)
    assert case == "x08-decanter", case
    records = checkout.worker("x08records", shas=list(X08_RECORDS))["content"]
    outcomes = []
    try:
        wheel_run = x08_run(wheel, work, records)
        outcomes.append(check_case_s1(wheel, wheel_run))
    except CheckError as error:
        return [Outcome("S-1", False, str(error)), Outcome("S-5", False, "not run (no S-1)")]
    try:
        checkout_run = x08_run(checkout, work, records)
    except CheckError as error:
        return [*outcomes, Outcome("S-5", False, f"checkout run: {error}")]
    problems, numbers = x08_problems(checkout_run)
    replay = check_s5(wheel, checkout, wheel_run, checkout_run, work)
    replay.detail["checkout_run"] = numbers
    if problems:
        replay = Outcome(
            "S-5", False, f"checkout run: {'; '.join(problems)} | {replay.line}", replay.detail
        )
    return [*outcomes, replay]


# -- --case w3-seider-vcm: the W3 registration §9 on the public route (VCM.A18) ----------------


def script_module(path: Path) -> ModuleType:
    """A module of `scripts/` loaded by its file path (the wheel ships no `scripts/`)."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # `@dataclass` resolves its module by name
    spec.loader.exec_module(module)
    return module


def typed_refusal(document: Any, codes: frozenset[str]) -> str | None:
    """The first string in `document` whose head (before any parenthesis) is a §8/§10 refusal."""
    if isinstance(document, str):
        return document if document.split("(", 1)[0] in codes else None
    if isinstance(document, Mapping):
        document = list(document.values())
    if not isinstance(document, list):
        return None
    return next((f for f in (typed_refusal(i, codes) for i in document) if f is not None), None)


def write_ledger(head: str, row: Mapping[str, Any]) -> Path:
    """§9: the run's row appended, one JSON line, to `evidence/W3/<head>/ledger.jsonl`."""
    ledger = ROOT / "evidence" / "W3" / head / "ledger.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row) + "\n")
    return ledger


def w3_checkout_run(checkout: Tree, work: Path, records: str) -> dict[str, Any]:
    """The case on the checkout through its CLI (S-5's second bundle): the five records
    registered (as on the wheel), committed, solved."""
    project = work / "projects" / "w3-checkout"
    checkout.init(project, "e2e-w3-checkout")
    checkout.ok(project, "register_record", {"file": {"format": RECORD_FORMAT, "content": records}})
    committed = checkout.ok(project, "commit_change", read_json(W3 / "changeset.json"))
    if committed["status"] != "committed":
        raise CheckError(f"the change set ended {committed['status']}")
    solved = checkout.ok(
        project, "solve", {"revision_id": committed["revision_id"], "policy_id": "default"}
    )
    return {
        "solved": {k: solved[k] for k in ("job_status", "outcome", "verification_status")},
        "bundle": bundle_of(project, solved["job_id"]),
    }


def w3_case(wheel: Tree, checkout: Tree, work: Path, head: str) -> list[Outcome]:
    """S-1: the wheel's run graded (worker `w3grade`) with A18 from S-5, the ledger row written;
    S-5: both trees' bundles replayed in both directions (the checkout's run VERIFIED)."""
    vg = script_module(ROOT / "scripts" / "w3" / "vcm_grade.py")
    shas = list(script_module(ROOT / "scripts" / "w3" / "vcm_case.py").RECORDS.values())
    project = work / "projects" / "w3-wheel"
    try:
        records = checkout.worker("x08records", shas=shas)["content"]
        run = wheel.worker(
            "w3grade", project=str(project), project_id="e2e-w3-wheel", records=records
        )
    except CheckError as error:
        return [Outcome("S-1", False, str(error)), Outcome("S-5", False, "not run (no S-1)")]
    if run["stage"] != "graded":
        reason = typed_refusal(run["document"], vg.REFUSALS)
        text = f"{run['stage']} exited {run['code']}: {json.dumps(run['document'])[:300]}"
        if reason is not None:  # §8 refused: no comparison, no bundle, no replay
            row = vg.ledger_row(
                vg.grade_refusal(reason),
                commit=head,
                iterations=0,
                wall_s=run["api_wall_s"],
                notices=[],
                bundle_sha256=None,
                replay=None,
            )
            text = f"{text} | ledger {write_ledger(head, row)}: {json.dumps(row)}"
        return [
            Outcome("S-1", False, text, {"run": run}),
            Outcome("S-5", False, "not run (no S-1 bundle)"),
        ]
    wheel_run = {"bundle": Path(run["bundle"])}
    try:
        checkout_run = w3_checkout_run(checkout, work, records)
        replay = check_s5(wheel, checkout, wheel_run, checkout_run, work)
        if tuple(checkout_run["solved"].values()) != ("completed", "CONVERGED", "VERIFIED"):
            replay.passed = False
            replay.line = f"checkout run: {checkout_run['solved']} | {replay.line}"
    except CheckError as error:
        replay = Outcome("S-5", False, f"checkout run: {error}")
    a18 = a18_verdict(replay.detail)
    checks = [vg.Check(**c) for c in run["checks"]]
    found = vg.grade(checks, b_mismatch=run["b_mismatch"], replay=a18)
    row = vg.ledger_row(
        found,
        commit=head,
        iterations=sum(run["iterations"]),
        wall_s=run["wall_s"],
        notices=run["notices"],
        bundle_sha256=read_json(wheel_run["bundle"] / "run-manifest.json")["manifest_sha256"],
        replay=a18,
    )
    ledger = write_ledger(head, row)
    text = (
        f"w3-seider-vcm on the wheel: {'/'.join(run['solved'].values())}, "
        f"{len(run['iterations'])} attempt(s), {sum(run['iterations'])} iterations, solve "
        f"{run['wall_s']:.1f} s (api {run['api_wall_s']:.1f} s); (a) "
        f"{sum(c.passed for c in checks)}/{len(checks)} met, A13 {len(run['b_mismatch'])} rows, "
        f"A18 {a18}; ledger {found.outcome} reason {found.reason}"
    )
    passed = found.outcome == "verified"
    outcome = Outcome(
        "S-1",
        passed,
        text if passed else f"{text} | row {json.dumps(row)}",
        {"run": run, "row": row, "ledger": str(ledger)},
        [
            "worker w3grade on the wheel: api commit_change and solve (default) through the "
            "CLI's main in-process, run_v2_compiled spied (returned unchanged), graded by "
            "scripts/w3/vcm_grade.py loaded by path; the bundle's run-manifest digest",
        ],
    )
    return [outcome, replay]


# -- workers: run inside the tree under test -----------------------------------------------------


def _worker_header() -> dict[str, Any]:
    import openflowsheet

    return {"openflowsheet": str(Path(openflowsheet.__file__).resolve())}


def worker_admission(payload: Mapping[str, Any]) -> dict[str, Any]:
    from openflowsheet.application.validation import v2_admission
    from openflowsheet.revision_v2 import parse

    document = read_json(FB04 / "revision.json")
    admission = v2_admission(parse(document))
    return {"outcome": admission.outcome, "refusals": len(admission.refusals)}


def _admitted_check_policy() -> Any:
    from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
    from openflowsheet.verify.verdict import REGISTERED_POLICY_ID, CheckPolicy

    return CheckPolicy(policy_id=REGISTERED_POLICY_ID, tolerances=dict(KIND_TOLERANCE))


def worker_outlet(payload: Mapping[str, Any]) -> dict[str, Any]:
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.run.bundle import read_artifact
    from openflowsheet.run.replay_v2 import installation_stack, served_stack

    bundle = Path(payload["bundle"])
    document = read_artifact(bundle, "revision.json")
    run = run_v2_compiled(
        document,
        served_stack(bundle, installation_stack()),
        F6_COMPILED_V1,
        _admitted_check_policy(),
    )
    at = run.state()
    (outlet,) = [s for s in run.certified.stream_points if s.connection == "S2"]
    recorded = read_artifact(bundle, "solution-state.json")["variables"]
    return {
        "beta": str(dict(outlet.amounts)["VAPOR"] / at["S2@mixed~n[H2O]"]),
        "T": str(outlet.temperature),
        "signature": list(outlet.signature),
        "state_equals_bundle": {k: at[k] for k in recorded} == recorded,
    }


def worker_native(payload: Mapping[str, Any]) -> dict[str, Any]:
    from openflowsheet.application import revision_run
    from openflowsheet.application.jobs.runner import record_stack
    from openflowsheet.application.revision_replay import reproduce_bundle
    from openflowsheet.application.v2_compiled_run import converged_states
    from openflowsheet.canonical import file_sha256
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.registry import default_registry
    from openflowsheet.run import bundle_v2
    from openflowsheet.run.bundle import MANIFEST_NAME, read_artifact
    from openflowsheet.run.manifest_v2 import BUNDLE_FORMAT, extensions_used_rows

    bundle = Path(payload["bundle"])
    scratch = Path(payload["work"])
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    store = record_stack(Path(payload["project"]))
    manifest_document = read_json(bundle / MANIFEST_NAME)
    manifest, _ = bundle_v2.read_manifest(bundle)
    artifacts = bundle / "artifacts"
    integrity = bundle_v2.verify_bundle(bundle)
    problems: list[str] = []
    if manifest_document.get("bundle_format") != BUNDLE_FORMAT:
        problems.append(f"bundle_format {manifest_document.get('bundle_format')}")
    if not integrity.ok:
        problems.append("verify_bundle")
    data_lock_ok = file_sha256(artifacts / "data-lock.json") == manifest.data_lock_sha256
    snapshot_ok = (
        file_sha256(artifacts / "registry-snapshot.json")
        == manifest.environment_registry.snapshot_sha256
    )
    if not data_lock_ok:
        problems.append("data-lock sha")
    if not snapshot_ok:
        problems.append("registry-snapshot sha")
    # The write: the bundle's revision run once more as the route runs it (its records read from
    # the project's stack), for `entries_read` at the converged state and the write's usage set.
    document = read_artifact(bundle, "revision.json")
    lock = read_artifact(bundle, "data-lock.json")
    runs: list[Any] = []
    written: list[Any] = []
    revision_run.run_v2_compiled_session(
        document,
        scratch / "write",
        run_id="slice-e2e-s4-write",
        store=store,
        policy=F6_COMPILED_V1,
        check_policy=_admitted_check_policy(),
        policy_requested=manifest.policy_id,
        on_run=runs.append,
        on_usage=written.append,
    )
    run = runs[0]
    read = sorted(
        {
            (r.component, r.entry)
            for point in converged_states(run)
            for r in run.problem.model.entries_read(point)
        }
    )
    evidence = read_artifact(bundle, "run-evidence.json")
    listed = sorted((e["component"], e["entry"]) for e in evidence["validation"]["entries"])
    if listed != read:
        problems.append(f"validation entries {listed} != entries_read {read}")
    derived = extensions_used_rows(
        default_registry()
        .extensions_used(revision_run._v2_references(document, lock, store))
        .descriptors  # noqa: SLF001
    )
    derived_equal = tuple(map(tuple, manifest.extensions_used)) == tuple(map(tuple, derived))
    if not derived_equal:
        problems.append("extensions_used != D8's set derived from the documents")
    # The rerun: `reproduce_bundle`'s own session, its usage handed over as the route hands it.
    handed: list[Any] = []
    original = revision_run.run_v2_compiled_session

    def spying(*arguments: Any, on_usage: Any, **keywords: Any) -> Any:
        def both(used: Any) -> None:
            handed.append(used)
            on_usage(used)

        return original(*arguments, on_usage=both, **keywords)

    revision_run.run_v2_compiled_session = spying  # type: ignore[assignment]
    try:
        report = reproduce_bundle(
            bundle,
            rerun=True,
            rerun_directory=scratch / "rerun",
            run_id="slice-e2e-s4-rerun",
            store=store,
        ).report
    finally:
        revision_run.run_v2_compiled_session = original  # type: ignore[assignment]
    if (report.mode, report.verdict) != ("exact_replay", "MATCH") or not handed:
        problems.append(f"rerun {report.mode} {report.verdict}, usage sets {len(handed)}")
    usage = tuple(handed[0]) if handed else ()
    write_usage = tuple(written[0])
    declared = {tuple(row[:3]) for row in manifest.extensions_used}
    required = {
        ("property_method", METHOD),
        ("connection_definition", DEFINITION),
        ("unit_model", "std.feed"),
        ("unit_model", "std.turbine"),
        ("unit_model", "std.sink"),
    }
    names = {(kind, ident) for kind, ident, _ in usage}
    if not usage or not required <= names:
        problems.append(f"rerun usage lacks {sorted(required - names)}")
    write_equal = usage == write_usage
    subset = set(usage) <= declared
    if not write_equal:
        problems.append("rerun usage != write usage")
    if not subset:
        problems.append("rerun usage not within extensions_used")
    return {
        "bundle_format": manifest_document.get("bundle_format"),
        "integrity_ok": integrity.ok,
        "data_lock_ok": data_lock_ok,
        "snapshot_ok": snapshot_ok,
        "validation_entries": [list(e) for e in listed],
        "entries_read": [list(e) for e in read],
        "extensions_used": [list(row[:3]) for row in manifest.extensions_used],
        "extensions_derived_equal": derived_equal,
        "rerun_usage": [list(row) for row in usage],
        "write_usage_equal": write_equal,
        "subset": subset,
        "problems": problems,
    }


def worker_reproduce(payload: Mapping[str, Any]) -> dict[str, Any]:
    from openflowsheet.application.jobs.runner import record_stack
    from openflowsheet.application.revision_replay import reproduce_bundle
    from openflowsheet.run.bundle import MANIFEST_NAME
    from openflowsheet.run.manifest_v2 import RunManifestV2  # noqa: F401

    bundle = Path(payload["bundle"])
    scratch = Path(payload["scratch"])
    shutil.rmtree(scratch / "rerun", ignore_errors=True)
    reproduction = reproduce_bundle(
        bundle,
        rerun=True,
        rerun_directory=scratch / "rerun",
        run_id="slice-e2e-reproduce",
        store=record_stack(Path(payload["project"])),
    )
    report = reproduction.report
    recorded = read_json(bundle / MANIFEST_NAME)
    fresh = reproduction.rerun_manifest
    problems: list[str] = []
    if (report.mode, report.verdict) != ("exact_replay", "MATCH") or report.differences:
        problems.append(f"{report.mode} {report.verdict} {report.differences}")
    if fresh is None:
        problems.append("no rerun manifest")
        return {**_equal_none(), "problems": problems}
    equal = {
        "structural_sha256": fresh.structural_sha256 == recorded["structural_sha256"],
        "artifact_r0_sha256": fresh.artifact_r0_sha256 == recorded["artifact_r0_sha256"],
    }
    states_recorded = state_hashes(bundle)
    states_rerun = state_hashes(scratch / "rerun")
    equal["state_sha256"] = bool(states_recorded) and states_recorded == states_rerun
    for name, same in equal.items():
        if not same:
            problems.append(f"{name} differs")
    return {
        "equal": equal,
        "state_sha256_count": sum(len(v) for v in states_recorded.values()),
        "problems": problems,
    }


def _equal_none() -> dict[str, Any]:
    return {"equal": {}, "state_sha256_count": 0}


def worker_s6write(payload: Mapping[str, Any]) -> dict[str, Any]:
    from openflowsheet.application.jobs.runner import record_stack
    from openflowsheet.application.revision_run import run_v2_compiled_session
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    document = read_json(Path(payload["revision"]))
    document["component_set"]["components"][0]["record"] = payload["record"]
    out = Path(payload["out"])
    shutil.rmtree(out, ignore_errors=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest = run_v2_compiled_session(
        document,
        out,
        run_id="slice-e2e-s6",
        store=record_stack(Path(payload["project"])),
        policy=F6_COMPILED_V1,
        check_policy=_admitted_check_policy(),
        policy_requested="default",
    )
    embedded = [name for name in manifest.artifacts if name.startswith("records/")]
    lock = read_json(out / "artifacts" / "data-lock.json")
    return {
        "bundle": str(out),
        "outcome": manifest.outcome,
        "verification_status": manifest.verification_status,
        "embedded": embedded,
        "referenced": payload["record"] in json.dumps(lock),
    }


def worker_r0compare(payload: Mapping[str, Any]) -> dict[str, Any]:
    from openflowsheet.run.bundle import MANIFEST_NAME, read_artifact
    from openflowsheet.run.identity import r0_projection

    parts = {}
    for key in ("a", "b"):
        directory = Path(payload[key])
        manifest = read_json(directory / MANIFEST_NAME)
        artifacts = {
            name: read_artifact(directory, name)
            for name in manifest["artifacts"]
            if not name.startswith("records/")
        }
        parts[key] = (r0_projection(artifacts), manifest)
    (pa, ma), (pb, mb) = parts["a"], parts["b"]
    return {
        "certificate_r0_equal": json.dumps(pa["certificate"], sort_keys=True)
        == json.dumps(pb["certificate"], sort_keys=True),
        "artifact_r0_equal": ma["artifact_r0_sha256"] == mb["artifact_r0_sha256"],
        "data_lock_differs": ma["data_lock_sha256"] != mb["data_lock_sha256"],
        "data_lock_sha256": [ma["data_lock_sha256"], mb["data_lock_sha256"]],
    }


def worker_x08records(payload: Mapping[str, Any]) -> dict[str, Any]:
    """The X08 (or W3) records' identity projections from the checkout's legacy store, as one
    `record-v2-json` file's content (the wheel ships no `benchmarks/x08`, no `records/`)."""
    from openflowsheet.records.identity import identify
    from openflowsheet.records.importers.legacy import available_records

    wanted = set(payload["shas"])
    found = [r for r in available_records() if identify(r).record_sha256 in wanted]
    if len(found) != len(wanted):
        raise CheckError(f"{len(found)} of the {len(wanted)} records in the legacy store")
    return {"content": json.dumps(found), "count": len(found)}


def _in_process_api(project: Path, operation: str, request: Mapping[str, Any]) -> tuple[int, Any]:
    """One `openflowsheet api` operation through the CLI's `main` in this process."""
    from openflowsheet.application.cli import main as cli

    file = project.parent / f"{project.name}-{operation}.json"
    file.write_text(json.dumps(request), encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli(["api", operation, "--project", str(project), "--json-file", str(file)])
    return code, _json_tail(out.getvalue())


def worker_w3grade(payload: Mapping[str, Any]) -> dict[str, Any]:
    """VCM's S-1 in the tree under test: `changeset.json` committed to an empty project and solved
    under `default` through the CLI's `api` entry in this process, the route's `V2CompiledRun`
    spied and returned unchanged (as `tests/w3/test_seider_vcm.py` `_solve`/`_observe`), graded
    by `scripts/w3/vcm_grade.py` (loaded from the checkout by path; it imports this tree's
    `openflowsheet`): the (a) checks, A13's rows, the iterations, the wall, the notices, the
    bundle."""
    from openflowsheet.application import v2_compiled_run
    from openflowsheet.application.cli import main as cli
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.run.manifest import policy_sha256

    vg = script_module(ROOT / "scripts" / "w3" / "vcm_grade.py")
    project = Path(payload["project"])
    project.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        if cli(["project", "init", str(project), "--project-id", payload["project_id"]]) != 0:
            raise CheckError("project init failed")
    request = {"file": {"format": RECORD_FORMAT, "content": payload["records"]}}
    code, registered = _in_process_api(project, "register_record", request)
    if code != 0:
        return {"stage": "register_record", "code": code, "document": registered, "api_wall_s": 0.0}
    code, committed = _in_process_api(project, "commit_change", read_json(W3 / "changeset.json"))
    if code != 0 or committed.get("status") != "committed":
        return {"stage": "commit_change", "code": code, "document": committed, "api_wall_s": 0.0}
    runs: list[tuple[Any, Any, float]] = []
    original = v2_compiled_run.run_v2_compiled

    def spy(*arguments: Any, **keywords: Any) -> Any:
        started = time.perf_counter()
        run = original(*arguments, **keywords)
        runs.append((run, arguments[2], time.perf_counter() - started))
        return run

    v2_compiled_run.run_v2_compiled = spy
    try:
        started = time.perf_counter()
        request = {"revision_id": committed["revision_id"], "policy_id": "default"}
        code, solved = _in_process_api(project, "solve", request)
        api_wall = time.perf_counter() - started
    finally:
        v2_compiled_run.run_v2_compiled = original
    if code != 0 or len(runs) != 1:
        return {"stage": "solve", "code": code, "document": solved, "api_wall_s": api_wall}
    ((run, policy, solve_wall),) = runs
    bundle = bundle_of(project, solved["job_id"])
    evidence = read_json(bundle / "artifacts" / "run-evidence.json")
    capped = policy_sha256(policy) == policy_sha256(F6_COMPILED_V1)
    revision = read_json(W3 / "revision.json")
    observed = vg.observe(run, evidence, solve_wall, capped, revision)
    reference = vg.load_reference()
    return {
        "stage": "graded",
        "code": code,
        "solved": {k: solved[k] for k in ("job_status", "outcome", "verification_status")},
        "bundle": str(bundle),
        "checks": [dataclasses.asdict(c) for c in vg.grade_a(observed, reference)],
        "b_mismatch": vg.check_a13(vg.book_cells(observed, reference)),
        "iterations": list(observed.iterations),
        "wall_s": observed.wall_s,
        "api_wall_s": api_wall,
        "notices": list(observed.notices),
    }


WORKERS: Final[dict[str, Callable[[Mapping[str, Any]], dict[str, Any]]]] = {
    "admission": worker_admission,
    "outlet": worker_outlet,
    "native": worker_native,
    "reproduce": worker_reproduce,
    "s6write": worker_s6write,
    "r0compare": worker_r0compare,
    "x08records": worker_x08records,
    "w3grade": worker_w3grade,
}


def run_worker(name: str, payload: Mapping[str, Any]) -> int:
    global ROOT, FB04, X08, W3  # noqa: PLW0603 - the worker runs from a copy of the script, outside the tree
    ROOT = Path(payload["root"])
    FB04 = ROOT / "benchmarks/f5/fb04"
    X08 = ROOT / "benchmarks/x08"
    W3 = ROOT / "benchmarks/w3"
    result = {**WORKERS[name](payload), **_worker_header()}
    print("WORKER " + json.dumps(result, sort_keys=True))
    return 0


# -- the run -------------------------------------------------------------------------------------


def build_wheel(work: Path) -> Path:
    """The wheel at HEAD, built from a `git archive` of it (the tree is never written), installed
    `--no-deps` into `<work>/site`."""
    source = work / "src"
    wheels = work / "wheel"
    site = work / "site"
    for directory in (source, wheels, site):
        shutil.rmtree(directory, ignore_errors=True)
        directory.mkdir(parents=True)
    archive = subprocess.run(
        ["git", "-C", str(ROOT), "archive", "HEAD"], capture_output=True, check=True
    )
    subprocess.run(["tar", "-x", "-C", str(source)], input=archive.stdout, check=True)
    env = _environment("")
    del env["PYTHONPATH"]
    for command in (
        [sys.executable, "-m", "pip", "wheel", "--no-deps", "-q", "-w", str(wheels), str(source)],
    ):
        done = _run(command, env, work)
        if done.returncode != 0:
            raise CheckError(f"wheel build failed: {done.stderr[-600:]}")
    (wheel,) = wheels.glob("openflowsheet-*.whl")
    done = _run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-deps",
            "-q",
            "--target",
            str(site),
            str(wheel),
        ],
        env,
        work,
    )
    if done.returncode != 0:
        raise CheckError(f"wheel install failed: {done.stderr[-600:]}")
    return site


def execute(arguments: argparse.Namespace) -> int:
    """`_execute` in `--work`, or in a fresh temp dir that is emptied afterwards except for
    `slice_e2e.json` (each run's wheel, venv and projects held about 11k inodes; 47 left in /tmp
    filled TR09's inode table on 2026-12-07)."""
    if arguments.work is not None:
        return _execute(arguments, arguments.work.resolve())
    work = Path(tempfile.mkdtemp(prefix="slice-e2e-")).resolve()
    try:
        return _execute(arguments, work)
    finally:
        for child in work.iterdir():
            if child.name == "slice_e2e.json":
                continue
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child, ignore_errors=True)
            else:
                child.unlink(missing_ok=True)


def _execute(arguments: argparse.Namespace, work: Path) -> int:
    if work.is_relative_to(ROOT):
        print(
            f"--work {work} lies inside the tree; the harness never writes there", file=sys.stderr
        )
        return 2
    work.mkdir(parents=True, exist_ok=True)
    cwd = work / "cwd"
    cwd.mkdir(exist_ok=True)
    script = work / "bin" / "slice_e2e.py"
    script.parent.mkdir(exist_ok=True)
    shutil.copy(Path(__file__).resolve(), script)
    selected = arguments.only or list(CHECK_IDS)
    started = time.monotonic()
    head = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    print(f"# slice_e2e at {head}, work {work}", flush=True)
    shutil.rmtree(work / "projects", ignore_errors=True)
    outcomes: dict[str, Outcome] = {}
    detail: dict[str, Any] = {
        "head": head,
        "work": str(work),
        "python": sys.executable,
        "checks": {},
    }

    def record(outcome: Outcome) -> None:
        outcomes[outcome.check] = outcome
        detail["checks"][outcome.check] = {
            "passed": outcome.passed,
            "line": outcome.line,
            "surfaces": outcome.surfaces,
            "detail": outcome.detail,
        }
        print(format_line(outcome.check, outcome.passed, outcome.line), flush=True)

    wheel = checkout = None
    try:
        checkout = Tree("checkout", str(ROOT / "src"), ROOT / "src", cwd, work, script)
        detail["checkout_import"] = checkout.import_location()
        if arguments.site is not None:
            site = arguments.site.resolve()
            detail["wheel_built"] = False
            print(f"# --site {site}: NOT the built wheel; not D-S8 evidence", flush=True)
        else:
            site = build_wheel(work)
            detail["wheel_built"] = True
        wheel = Tree("wheel", str(site), site, cwd, work, script)
        detail["wheel_import"] = wheel.import_location()
    except Exception as error:
        detail["setup_fault"] = traceback.format_exc()
        print(f"# setup failed: {error}", file=sys.stderr)
        for check in selected:
            record(Outcome(check, False, f"setup failed: {str(error)[:300]}"))
        selected = []
    assert (wheel is None) == (checkout is None) or not selected
    if arguments.case is not None:
        return _finish_case(arguments.case, wheel, checkout, work, detail, started, record)
    # A check runs when chosen or when a chosen one reads its product (S-2 needs S-1's project;
    # S-5, S-6 and S-8 need both runs).
    needs = {
        "S-1": [],
        "S-2": ["S-1"],
        "S-3": [],
        "S-4": [],
        "S-5": ["S-2", "S-4"],
        "S-6": ["S-2", "S-4"],
        "S-7": [],
        "S-8": ["S-2"],
    }
    wanted: set[str] = set()
    pending = list(selected)
    while pending:
        check = pending.pop()
        if check not in wanted:
            wanted.add(check)
            pending.extend(needs[check])
    shared: dict[str, Any] = {}

    def step(check: str) -> Any:
        if check in outcomes or check not in wanted or wheel is None or checkout is None:
            return None
        for dependency in needs[check]:
            step(dependency)
        try:
            if check == "S-1":
                record(check_s1(wheel, work))
            elif check == "S-2":
                outcome, state = check_s2(wheel, work)
                shared["wheel"] = {**state, "tree": wheel}
                record(outcome)
            elif check == "S-3":
                record(check_s3(work))
            elif check == "S-4":
                outcome, state = check_s4(checkout, work)
                shared["checkout"] = state
                record(outcome)
            elif check == "S-5":
                record(check_s5(wheel, checkout, shared["wheel"], shared["checkout"], work))
            elif check == "S-6":
                record(check_s6(checkout, shared["checkout"], shared["wheel"], work))
            elif check == "S-7":
                record(check_s7(work))
            elif check == "S-8":
                record(check_s8(checkout, shared["wheel"], work))
        except Exception as error:  # a harness fault is a FAIL of the check, with its trace
            detail.setdefault("faults", {})[check] = traceback.format_exc()
            record(
                Outcome(check, False, f"harness fault: {type(error).__name__}: {str(error)[:600]}")
            )
        return None

    for check in CHECK_IDS:
        step(check)
    for check in selected:
        if check not in outcomes:
            record(Outcome(check, False, "not run (a check it reads did not complete)"))
    results = [outcomes[c].passed for c in CHECK_IDS if c in outcomes]
    summary = format_summary(results)
    detail["summary"] = summary
    detail["elapsed_seconds"] = round(time.monotonic() - started, 1)
    (work / "slice_e2e.json").write_text(
        json.dumps(detail, indent=1, sort_keys=True, default=str), encoding="utf-8"
    )
    print(f"# detail {work / 'slice_e2e.json'} ({detail['elapsed_seconds']} s)", flush=True)
    print(summary, flush=True)
    return 0 if results and all(results) else 1


def _finish_case(
    case: str,
    wheel: Tree | None,
    checkout: Tree | None,
    work: Path,
    detail: dict[str, Any],
    started: float,
    record: Callable[[Outcome], None],
) -> int:
    """`--case`: S-1 and S-5 of the case (a setup failure has recorded every check already)."""
    detail["case"] = case
    if wheel is not None and checkout is not None:
        try:
            for outcome in run_case(case, wheel, checkout, work, detail["head"]):
                record(outcome)
        except Exception as error:  # a harness fault is a FAIL of the checks not yet recorded
            detail.setdefault("faults", {})[case] = traceback.format_exc()
            for check in CASE_CHECK_IDS:
                if check not in detail["checks"]:
                    record(Outcome(check, False, f"harness fault: {type(error).__name__}: {error}"))
    results = [detail["checks"][c]["passed"] for c in CASE_CHECK_IDS if c in detail["checks"]]
    summary = format_case_summary(case, results)
    detail["summary"] = summary
    detail["elapsed_seconds"] = round(time.monotonic() - started, 1)
    (work / "slice_e2e.json").write_text(
        json.dumps(detail, indent=1, sort_keys=True, default=str), encoding="utf-8"
    )
    print(f"# detail {work / 'slice_e2e.json'} ({detail['elapsed_seconds']} s)", flush=True)
    print(summary, flush=True)
    return 0 if results and all(results) and len(results) == len(CASE_CHECK_IDS) else 1


def main(argv: Sequence[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    if arguments.worker is not None:
        return run_worker(arguments.worker, json.loads(arguments.payload))
    return execute(arguments)


if __name__ == "__main__":
    sys.exit(main())
