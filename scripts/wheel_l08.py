"""RC item `WHEEL-L08` (line 0.8's design note `docs/briefs/REL080-line-0.8.md` D-5): the installed
package *uses* what 0.8 adds to its data: the run kinds, the units that hold material in time and
the reactors, the scenario's schema, the environments' locks, the tools' descriptions.
`scripts/wheel_data_check.py --l08` runs it.

One probe runs once on the installed wheel and once on the checkout at C, on one machine, with one
BLAS thread, and the two are compared byte by byte, with no tolerance. Equality says that the wheel
is the checkout; that the numbers are right is judged in `tests/tx` and `tests/x13`.

- `wheel.built`, and `l08.probes`' exit codes (WL-1): the wheel is built from C and installed into a
  fresh environment, as in `WHEEL-DATA`; every exit code is 0.
- `l08.probes` (WL-2): the installed probe runs with `-I` from an empty folder and imports
  `openflowsheet` from that environment; the checkout's imports it from the checkout. Both have
  `F2_THREADS` = 1.
- `l08.inputs` (WL-3): the files of `INPUTS` are read from C with `git show` and their SHA-256 are
  in the record; both probes read these very texts.
- `l08.level_loop` (WL-4): the level loop by served operations only (`commit_change`; the scenario
  from `get_artifact` of `schema:dynamic-scenario`, `/examples/0`; `submit_run`; `wait_job`;
  `get_trajectory` with `every`): `completed`, `VERIFIED`, span `SPAN`, `complete`, one event,
  `EVENT`. The set of (kind, name, SHA-256) of its outputs is not empty and equal on both sides, and
  so are the rows of all its variables.
- `l08.reactors` (WL-5): the two change sets of `REACTORS` with the digests that `register_record`
  gave for `RECORDS`: the digests are equal on both sides, each solve is `CONVERGED` and `VERIFIED`,
  and the bytes of its `solution-certificate.json` are equal on both sides. The bundle and the run
  manifest are not compared: they differ between two runs of one checkout.
- `l08.unregistered` (WL-6): on the installed side each of the two change sets as it is, without the
  registration, validates `INVALID` with `component_unknown(CO)` in `SCHEMA-01`. When the records
  become package data this fails, and the release notes' phrase and L-X13-1 must go.
- `l08.data_files` (WL-7): the names and SHA-256 of `environments/locks/*`, of the reactor overlay
  and of `SCHEMAS`, which no other finding reads, read through the installed package, are those of
  C's tree, and there is a lock. The MCP binding's `tools()`, the list that `serve-mcp` serves, is
  not empty and is equal on both sides, each tool by the SHA-256 of its whole definition.
- `l08.control.*`: the controls of `CONTROLS`, each of which must fail exactly the check it names:
  one digest of one output changed; the installed probe without the registration; and the files of
  `DELETED` deleted from the environment: one lock, `runs.json` of the registry, the tools'
  descriptions, and either of `SCHEMAS`. All but the first are the whole probe again; a deleted
  file is put back.

    <venv>/bin/python -I scripts/wheel_l08.py --inputs I --out J [--in-checkout] [--unregistered]
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any

# `-I` leaves this folder off the path; at its end it hides nothing of the environment.
sys.path.append(str(Path(__file__).resolve().parent))
import wheel_data_check as wheel  # noqa: E402

LEVEL_LOOP = "examples/level-loop-revision.json"
RECORDS = "examples/reactor-records.json"
REACTORS = ("examples/gibbs-reactor.changeset.json", "examples/stirred-tank-reactor.changeset.json")
INPUTS = (LEVEL_LOOP, RECORDS, *REACTORS)
SPAN = [0.0, 600.0]
EVENT = "more_duty"
CERTIFICATE = "solution-certificate.json"
#: WL-6: what a reactor's own change set is refused for, and by which check.
UNKNOWN = ("SCHEMA-01", "component_unknown(CO)")
#: WL-7: the package's files, by their path in it.
LOCKS = "environments/locks"
OVERLAY = "adapters/pymrm/reactor-overlay.json"
EXCHANGE_SCHEMA = "_data/schemas/exchange-record.schema.json"
CHECKPOINT_SCHEMA = "_data/schemas/optimization-checkpoint.schema.json"
SCHEMAS = (EXCHANGE_SCHEMA, CHECKPOINT_SCHEMA)
#: The package's files that a control deletes from the environment, by the control: a pattern each.
DELETED = {
    "lock_deleted": f"{LOCKS}/nlp.pip.lock",
    "runs_deleted": "registry/builtin/runs.json",
    "descriptions_deleted": "application/bindings/descriptions/*.md",
    "exchange_schema_deleted": EXCHANGE_SCHEMA,
    "checkpoint_schema_deleted": CHECKPOINT_SCHEMA,
}
#: The controls and the findings each must fail, no other.
CONTROLS: dict[str, tuple[str, ...]] = {
    "output_digest": ("level_loop",),
    "lock_deleted": ("data_files",),
    "unregistered": ("reactors",),
    "runs_deleted": ("level_loop",),
    "descriptions_deleted": ("data_files",),
    "exchange_schema_deleted": ("data_files",),
    "checkpoint_schema_deleted": ("data_files",),
}
#: Bounds of the probe's own loops, so that one that never ends fails by name.
MAX_PAGES = 200
WAIT_S = 1800.0

type Document = dict[str, Any]

# -- the probe -------------------------------------------------------------------------------------


class Client:
    """A caller that has the served operations of a new project and nothing else."""

    def __init__(self, project: Path) -> None:
        from openflowsheet.application.local import LocalApplication  # noqa: PLC0415

        LocalApplication.create(project).close()
        self.app = LocalApplication.open(project)

    def __enter__(self) -> Client:
        self.app.__enter__()
        return self

    def __exit__(self, *raised: Any) -> None:
        self.app.__exit__(*raised)

    def call(self, name: str, **request: Any) -> Document:
        from openflowsheet.application.operations import dispatch  # noqa: PLC0415

        answer: Document = dispatch(self.app, name, request)
        return answer

    def pages(self, name: str, member: str, **request: Any) -> list[Any]:
        """The items of `member` over every page."""
        found: list[Any] = []
        cursor = None
        for _ in range(MAX_PAGES):
            page = self.call(name, **request, **({} if cursor is None else {"cursor": cursor}))
            found += page[member]
            cursor = page["next_cursor"]
            if cursor is None:
                return found
        raise RuntimeError(f"{name}: pagination did not end")


def level_loop(client: Client, inputs: Mapping[str, str]) -> Document:
    """WL-4's answers."""
    given = json.loads(inputs[LEVEL_LOOP])
    named = {name: given.pop(name) for name in ("revision_id", "parent_revision")}
    revision = named["revision_id"]
    edits = [{"operation": "set", "path": [name], "value": given[name]} for name in given]
    client.call(
        "commit_change",
        edits=edits,
        new_revision_id=revision,
        expected_revision=named["parent_revision"],
        idempotency_key="level-loop",
    )
    (stored,) = client.call("list_revisions")["items"]
    example = {"artifact_id": "schema:dynamic-scenario", "pointer": "/examples/0", "depth": 12}
    scenario = client.call("get_artifact", **example)["value"]
    scenario["revision"] = stored["content_sha256"]
    job_id = client.call(
        "submit_run",
        run_kind={"id": "transient"},
        documents={
            "revision": {"revision_id": revision},
            "dynamic_scenario": {"document": scenario},
        },
        idempotency_key="level-loop-run",
    )["job_id"]
    client.call("wait_job", job_id=job_id, timeout_s=WAIT_S)
    job = client.call("get_job", job_id=job_id)
    answer = client.call("get_job_result", job_id=job_id)
    result = answer["result"]["artifact_id"]
    events = client.call("get_artifact", artifact_id=result, pointer="/events", depth=6)["value"]
    ids = [v["id"] for v in client.pages("get_trajectory", "variables", job_id=job_id)]
    rows = [
        client.pages(
            "get_trajectory", "rows", job_id=job_id, variables=ids[k : k + 100], every=True
        )
        for k in range(0, len(ids), 100)
    ]
    seen = client.call("get_trajectory", job_id=job_id)
    return {
        "status": job["status"],
        "verification_status": answer["verification_status"],
        "span": seen["span"],
        "complete": seen["complete"],
        "events": [event["id"] for event in events],
        "outputs": sorted([o["kind"], o["name"], o["sha256"]] for o in job["outputs"]),
        "variables": len(ids),
        "rows": len(rows[0]) if rows else 0,
        "rows_sha256": wheel.sha256(json.dumps(rows).encode()),
    }


def _components(change: Mapping[str, Any]) -> list[Document]:
    (edit,) = (edit for edit in change["edits"] if edit["path"] == ["component_set"])
    found: list[Document] = edit["value"]["components"]
    return found


def registered(client: Client, inputs: Mapping[str, str]) -> dict[str, str]:
    """The digest that `register_record` gives each record of `RECORDS`, by its component."""
    file = {"format": "record-v2-json", "content": inputs[RECORDS]}
    results = client.call("register_record", file=file)["results"]
    ids = [record["id"] for record in json.loads(inputs[RECORDS])]
    return {name: found["record_sha256"] for name, found in zip(ids, results, strict=True)}


def reactor(client: Client, inputs: Mapping[str, str], name: str, register: bool) -> Document:
    """WL-5's answers for the change set `name`, its records the registered ones; without
    `register`, its own."""
    change = json.loads(inputs[name])
    digests = registered(client, inputs) if register else {}
    for component in _components(change):
        component["record"] = digests.get(component["id"], component["record"])
    client.call("commit_change", **change)
    solved = client.call("solve", revision_id=change["new_revision_id"], policy_id="default")
    (job,) = client.call("list_jobs")["items"]
    (certificate,) = (o for o in job["outputs"] if o["name"].endswith(CERTIFICATE))
    return {
        "digests": digests,
        "outcome": solved["outcome"],
        "verification_status": solved["verification_status"],
        "certificate_sha256": wheel.sha256(client.app.artifact_bytes(certificate["artifact_id"])),
    }


def unregistered(client: Client, text: str) -> Document:
    """WL-6's answer for the change set `text` as it is."""
    change = json.loads(text)
    client.call("commit_change", **change)
    asked = {"revision_id": change["new_revision_id"], "task": "simulation"}
    report = client.call("validate", **asked)
    checks = {check["id"]: check["message"] for check in report["checks"]}
    return {"status": report["status"], "checks": checks}


def data_files() -> dict[str, str]:
    """WL-7's names and SHA-256, read through the package."""
    from importlib.resources import files  # noqa: PLC0415

    package = files("openflowsheet")
    found = {f"{LOCKS}/{f.name}": f for f in package.joinpath(LOCKS).iterdir() if f.is_file()}
    named = {name: package.joinpath(name) for name in (OVERLAY, *SCHEMAS)}
    found |= {name: file for name, file in named.items() if file.is_file()}
    return {name: wheel.sha256(file.read_bytes()) for name, file in sorted(found.items())}


def served_tools() -> dict[str, str]:
    """WL-7's tools: the SHA-256 of each definition as `serve-mcp` lists it, by the tool's name."""
    from openflowsheet.application.bindings import mcp  # noqa: PLC0415

    return {
        tool.name: wheel.sha256(json.dumps(tool.model_dump(mode="json"), sort_keys=True).encode())
        for tool in mcp.tools()
    }


def _said(answer: Callable[[], Any]) -> Any:
    """`answer()`, or `{"error": ...}`: a part that raises fails its own check by name."""
    try:
        return answer()
    except Exception as error:  # noqa: BLE001
        return {"error": wheel._raised(error)}


def probe(inputs: Mapping[str, str], checkout: bool, register: bool = True) -> Document:
    found = wheel._installation(checkout, "--l08")
    found["prefix"] = sys.prefix
    found["isolated"] = bool(sys.flags.isolated)
    found["cwd_empty"] = not os.listdir()
    found["threads"] = {name: os.environ.get(name) for name in wheel.F2_THREADS}
    found["inputs"] = {name: wheel.sha256(text.encode()) for name, text in inputs.items()}
    with tempfile.TemporaryDirectory(prefix="wheel-l08-") as scratch:
        projects = Path(scratch)
        with Client(projects / "level-loop") as client:
            found["level_loop"] = _said(lambda: level_loop(client, inputs))
        found["reactors"], found["unregistered"] = {}, {}
        for k, name in enumerate(REACTORS):
            with Client(projects / f"registered-{k}") as client:
                found["reactors"][name] = _said(
                    lambda client=client, name=name: reactor(client, inputs, name, register)
                )
            with Client(projects / f"unregistered-{k}") as client:
                found["unregistered"][name] = _said(
                    lambda client=client, name=name: unregistered(client, inputs[name])
                )
    found["data_files"], found["tools"] = _said(data_files), _said(served_tools)
    return found


# -- the judgement ---------------------------------------------------------------------------------


def _hex(value: Any) -> bool:
    return isinstance(value, str) and wheel.HEX64.fullmatch(value) is not None


def _placed(installed: Mapping[str, Any], checkout: Mapping[str, Any]) -> bool:
    """WL-2: where each side's package is, and how the installed probe ran."""
    module, prefix = installed.get("module_file"), installed.get("prefix")
    if not module or not prefix or not checkout.get("module_file"):
        return False
    return (
        Path(module).resolve().is_relative_to(Path(prefix).resolve())
        and "site-packages" in Path(module).parts
        and installed.get("isolated") is True
        and installed.get("cwd_empty") is True
        and Path(checkout["module_file"]).resolve().is_relative_to(wheel.ROOT / "src")
    )


def _loop_ran(loop: Mapping[str, Any]) -> bool:
    """WL-4 on one side, with something to compare."""
    expected = {
        "status": "completed",
        "verification_status": "VERIFIED",
        "span": SPAN,
        "complete": True,
        "events": [EVENT],
    }
    return (
        {name: loop.get(name) for name in expected} == expected
        and bool(loop.get("outputs"))
        and bool(loop.get("variables"))
        and bool(loop.get("rows"))
        and _hex(loop.get("rows_sha256"))
    )


def _reactors_ran(side: Mapping[str, Any]) -> bool:
    """WL-5 on one side: in each project every record registered and the reactor solved."""
    reactors = side.get("reactors") or {}
    return set(reactors) == set(REACTORS) and all(
        bool(said.get("digests"))
        and all(_hex(digest) for digest in said["digests"].values())
        and (said.get("outcome"), said.get("verification_status")) == ("CONVERGED", "VERIFIED")
        and _hex(said.get("certificate_sha256"))
        for said in reactors.values()
    )


def _refused(side: Mapping[str, Any]) -> bool:
    """WL-6."""
    answers = side.get("unregistered") or {}
    check, told = UNKNOWN
    return set(answers) == set(REACTORS) and all(
        said.get("status") == "INVALID" and told in said.get("checks", {}).get(check, "")
        for said in answers.values()
    )


def _same_data(
    installed: Mapping[str, Any], checkout: Mapping[str, Any], files: Mapping[str, str]
) -> bool:
    """WL-7."""
    tools = installed.get("tools") or {}
    return (
        {OVERLAY, *SCHEMAS} <= set(files)
        and any(name.startswith(f"{LOCKS}/") for name in files)
        and installed.get("data_files") == dict(files)
        and bool(tools)
        and all(_hex(digest) for digest in tools.values())
        and tools == checkout.get("tools")
    )


def findings(
    installed: Mapping[str, Any],
    checkout: Mapping[str, Any],
    inputs: Mapping[str, str],
    files: Mapping[str, str],
) -> dict[str, bool]:
    """WL-2 to WL-7 from the two probe documents, the SHA-256 of the inputs at C (`inputs`) and
    those of C's files that WL-7 compares (`files`)."""
    sides = (installed, checkout)
    loops = [side.get("level_loop") or {} for side in sides]
    return {
        "placed": _placed(installed, checkout),
        "threads": all(
            side.get("threads") == dict.fromkeys(wheel.F2_THREADS, "1") for side in sides
        ),
        "inputs": set(inputs) == set(INPUTS)
        and all(side.get("inputs") == dict(inputs) for side in sides),
        "level_loop": all(_loop_ran(loop) for loop in loops) and loops[0] == loops[1],
        "reactors": all(_reactors_ran(side) for side in sides)
        and installed["reactors"] == checkout["reactors"],
        "unregistered": _refused(installed),
        "data_files": _same_data(installed, checkout, files),
    }


def _other_digest(installed: Mapping[str, Any]) -> Document:
    """The first control: the first output's digest with its first character changed."""
    edited = copy.deepcopy(dict(installed))
    output = edited["level_loop"]["outputs"][0]
    output[2] = ("1" if output[2][0] == "0" else "0") + output[2][1:]
    return edited


def controls(
    installed: Mapping[str, Any],
    checkout: Mapping[str, Any],
    probed: Mapping[str, Mapping[str, Any]],
    inputs: Mapping[str, str],
    files: Mapping[str, str],
) -> dict[str, list[str] | None]:
    """The findings that each of `CONTROLS` fails, sorted; `probed` has the installed probe's
    document of all but the first. None where there is nothing to judge."""
    documents = dict(probed)
    try:
        documents["output_digest"] = _other_digest(installed)
    except (KeyError, IndexError, TypeError):
        pass
    found: dict[str, list[str] | None] = {}
    for name in CONTROLS:
        document = documents.get(name)
        judged = findings(document, checkout, inputs, files) if document else None
        found[name] = None if judged is None else sorted(k for k, ok in judged.items() if not ok)
    return found


# -- the item --------------------------------------------------------------------------------------


def _git(*arguments: str) -> bytes:
    done = subprocess.run(["git", *arguments], cwd=wheel.ROOT, capture_output=True, check=False)
    return done.stdout if done.returncode == 0 else b""


def committed_inputs(commit: str) -> dict[str, str]:
    """The texts of `INPUTS` at `commit`; a file that the commit has not is left out."""
    texts = {name: _git("show", f"{commit}:{name}", "--").decode() for name in INPUTS}
    return {name: text for name, text in texts.items() if text}


def committed_files(commit: str) -> dict[str, str]:
    """The SHA-256 of the locks, of the overlay and of `SCHEMAS` in `commit`'s tree, by their path
    in the package (whose `_data/schemas` is a link to the repository's `schemas`)."""
    package, linked = "src/openflowsheet/", "_data/"
    paths = [
        f"{package}{LOCKS}/",
        f"{package}{OVERLAY}",
        *(s.removeprefix(linked) for s in SCHEMAS),
    ]
    named = _git("ls-tree", "-r", "--name-only", commit, *paths).decode().splitlines()
    return {
        path.removeprefix(package) if path.startswith(package) else linked + path: wheel.sha256(
            _git("show", f"{commit}:{path}", "--")
        )
        for path in named
    }


def probe_without(venv: Path, pattern: str, probe: Callable[[], int]) -> int | None:
    """`probe`'s exit code without the files of the package in `venv` that `pattern` names, each put
    back afterwards; None where there is none."""
    (package,) = venv.glob("lib/python*/site-packages/openflowsheet")
    files = [path.relative_to(package) for path in sorted(package.glob(pattern))]
    without: Callable[[], int | None] = probe
    for file in files:
        without = partial(wheel._probe_without_data, venv, without, file)
    return without() if files else None


def run_checks(commit: str, work: Path) -> tuple[list[Document], Document]:
    """Build the wheel at `commit` into `work`, install it into a fresh environment, probe it and
    the checkout, judge, then run the controls; the checks and the findings."""
    logs = work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    checks: list[Document] = []
    built, _ = wheel.wheel_members(wheel._built(commit, work, logs, checks))
    texts, files = committed_inputs(commit), committed_files(commit)
    inputs_path = work / "l08-inputs.json"
    inputs_path.write_text(json.dumps(texts), encoding="utf-8")
    outs = {
        name: work / f"l08-{name}.json"
        for name in ("installed", "checkout", "unregistered", *DELETED)
    }
    for path in outs.values():
        path.unlink(missing_ok=True)
    empty = work / "probe-cwd"
    empty.mkdir(exist_ok=True)
    threads = dict.fromkeys(wheel.F2_THREADS, "1")
    flags = [str(Path(__file__).resolve()), "--inputs", str(inputs_path), "--out"]
    exits: dict[str, int | None] = dict.fromkeys(("venv", "lock", "wheel", *outs))
    python = wheel._fresh_venv(work, built, logs, exits)

    def probe_wheel(name: str, *more: str) -> int:
        argv = [str(python), "-I", *flags, str(outs[name]), *more]
        return wheel._run(argv, logs / f"l08-{name}.log", cwd=empty, **threads)

    exits["checkout"] = wheel._run(
        [sys.executable, *flags, str(outs["checkout"]), "--in-checkout"],
        logs / "l08-checkout.log",
        PYTHONPATH=str(wheel.ROOT / "src"),
        **threads,
    )
    if exits["wheel"] == 0:
        exits["installed"] = probe_wheel("installed")
        exits["unregistered"] = probe_wheel("unregistered", "--unregistered")
        for name, pattern in DELETED.items():
            exits[name] = probe_without(work / "wheelvenv", pattern, partial(probe_wheel, name))
    documents = {name: wheel._json(path) for name, path in outs.items()}
    installed, checkout = documents.pop("installed"), documents.pop("checkout")
    sides = {"installed": installed, "checkout": checkout}
    shas = {name: wheel.sha256(text.encode()) for name, text in texts.items()}
    found = findings(installed, checkout, shas, files)

    def of_sides(*names: str) -> Document:
        return {n: {side: document.get(n) for side, document in sides.items()} for n in names}

    environment = ("venv", "lock", "wheel", "installed", "checkout")
    wheel._check(
        checks,
        "l08.probes",
        all(exits[name] == 0 for name in environment) and found["placed"] and found["threads"],
        exits=exits,
        **of_sides("module_file", "prefix", "isolated", "cwd_empty", "threads"),
    )
    wheel._check(checks, "l08.inputs", found["inputs"], sha256=shas)
    wheel._check(checks, "l08.level_loop", found["level_loop"], **of_sides("level_loop"))
    wheel._check(checks, "l08.reactors", found["reactors"], **of_sides("reactors"))
    wheel._check(
        checks, "l08.unregistered", found["unregistered"], installed=installed.get("unregistered")
    )
    wheel._check(
        checks,
        "l08.data_files",
        found["data_files"],
        installed=installed.get("data_files"),
        committed=files,
        **of_sides("tools"),
    )
    failed = controls(installed, checkout, documents, shas, files)
    for name, expected in CONTROLS.items():
        wheel._check(
            checks,
            f"l08.control.{name}",
            exits.get(name, 0) == 0 and failed[name] == sorted(expected),
            fails=failed[name],
            expected=sorted(expected),
        )
    return checks, {
        "controls": failed,
        "wheel_sha256": None if built is None else wheel.sha256(built.read_bytes()),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WHEEL-L08's probe")
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--in-checkout", action="store_true")
    parser.add_argument("--unregistered", action="store_true", help="the third control")
    given = parser.parse_args(argv)
    inputs = json.loads(given.inputs.read_text(encoding="utf-8"))
    found = probe(inputs, given.in_checkout, register=not given.unregistered)
    given.out.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
