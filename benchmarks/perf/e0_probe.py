"""LINE07 E0-0: the cold-start measurement (PERF-P2-design §9 row J0, §10.3). No product code.

    python benchmarks/perf/e0_probe.py importtime [--top 25]
    python benchmarks/perf/e0_probe.py store
    python benchmarks/perf/e0_probe.py reads --fixture F5|F1

`importtime`: `python -X importtime` of the modules the PERF runner's cold child imports before
its first boundary (`Child.prepare` plus the modules its v2_compiled route's boundaries name), as
one table sorted by cumulative time, and the import's wall time in a fresh process (median of 3).

`store`: the legacy store's fill (`records.stack.INSTALLATION_LEGACY.store()`, the runner's
`store` boundary) in a fresh process, split into read and hash, YAML parse (PyYAML's pure-Python
`SafeLoader`, as the code does), object build (D12's mapping and D2's `identify`, the process
registry built before the window) and the in-memory store's `add`; then the same files parsed
by libyaml (`yaml.CSafeLoader`), with the parsed documents compared for equality.

`reads`: a cold `api solve` of the fixture's template project (built in a temporary directory as
the runner's setup does), with the legacy store's reads counted: distinct SHAs read by `record`
or `object_bytes`, and `shas_for` lookups. Every command prints JSON on stdout.
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]

#: `Child.prepare`'s imports and the v2_compiled route's boundary modules (protocol.json).
COLD_IMPORTS = (
    "openflowsheet.application.cli",
    "openflowsheet.application.jobs.runner",
    "openflowsheet.application.local",
    "openflowsheet.application.operations",
    "openflowsheet.application.revision_run",
    "openflowsheet.application.v2_compiled_run",
    "openflowsheet.verify.v2_certificate",
    "openflowsheet.application.job_service",
    "openflowsheet.registry.discovery",
    "openflowsheet.registry",
    "openflowsheet.records.stack",
    "openflowsheet.application.admission",
)

#: Heavy modules whose presence after a cold solve says whether deferring their import pays.
WATCHED = (
    "scipy.stats",
    "scipy.sparse",
    "scipy.optimize",
    "scipy.linalg",
    "jsonschema",
    "yaml",
    "openflowsheet.studies",
    "openflowsheet.models.syn001",
    "openflowsheet.orchestrator",
    "openflowsheet.run.compare",
    "openflowsheet.application.coupled_run",
)


def _python(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *arguments], capture_output=True, text=True, check=True, cwd=ROOT
    )


def importtime(top: int) -> dict[str, Any]:
    statement = "; ".join(f"import {name}" for name in COLD_IMPORTS)
    rows = []
    for line in _python("-X", "importtime", "-c", statement).stderr.splitlines():
        if not line.startswith("import time:") or "imported package" in line:
            continue
        self_us, cumulative_us, name = (part.strip() for part in line[12:].split("|"))
        rows.append((int(cumulative_us), int(self_us), name))
    rows.sort(reverse=True)
    timed = f"import time as t; s = t.perf_counter(); {statement}; print(t.perf_counter() - s)"
    walls = [float(_python("-c", timed).stdout) for _ in range(3)]
    return {
        "modules": len(rows),
        "wall_s_median_of_3": round(statistics.median(walls), 4),
        "top": [
            {"cumulative_ms": round(c / 1e3, 1), "self_ms": round(s / 1e3, 1), "module": n}
            for c, s, n in rows[:top]
        ],
    }


def store() -> dict[str, Any]:
    """In this process (call it in a fresh one): the legacy store's fill, split."""
    import yaml

    from openflowsheet.records import stack
    from openflowsheet.records.importers import legacy
    from openflowsheet.registry import default_registry

    t0 = time.perf_counter()
    default_registry()
    registry_s = time.perf_counter() - t0
    split = {"read_hash": 0.0, "yaml_parse": 0.0, "identify": 0.0, "import_file": 0.0}
    texts: list[str] = []

    def timed(key: str, function: Any) -> Any:
        def wrapped(*arguments: Any, **keywords: Any) -> Any:
            start = time.perf_counter()
            try:
                return function(*arguments, **keywords)
            finally:
                split[key] += time.perf_counter() - start

        return wrapped

    original_bytes = legacy.available_bytes

    def available_bytes(path: str) -> bytes | None:
        start = time.perf_counter()
        data = original_bytes(path)
        if data is not None:
            legacy.file_sha256(data)  # the hash `_held` does, timed here
            texts.append(data.decode("utf-8"))
        split["read_hash"] += time.perf_counter() - start
        return data

    setattr(legacy, "available_bytes", available_bytes)  # noqa: B010
    if hasattr(legacy, "yaml_load"):  # from E0: the module's own loader (libyaml when present)
        setattr(legacy, "yaml_load", timed("yaml_parse", legacy.yaml_load))  # noqa: B010
    else:  # before E0: `yaml.safe_load` through the module's `yaml`
        timed_load = staticmethod(timed("yaml_parse", yaml.safe_load))
        setattr(legacy, "yaml", type("Y", (), {"safe_load": timed_load}))  # noqa: B010
    setattr(legacy, "identify", timed("identify", getattr(legacy, "identify")))  # noqa: B009, B010
    setattr(legacy, "import_file", timed("import_file", legacy.import_file))  # noqa: B010
    records = legacy.available_records

    added = {"s": 0.0, "n": 0}

    def loader() -> list[Any]:
        found = records()
        return found

    filler = stack.LegacyStore(loader)
    from openflowsheet.records.store import RecordStore

    original_add = RecordStore.add

    def add(self: Any, record: Any, **keywords: Any) -> Any:
        start = time.perf_counter()
        try:
            return original_add(self, record, **keywords)
        finally:
            added["s"] += time.perf_counter() - start
            added["n"] += 1

    RecordStore.add = add  # type: ignore[method-assign]
    t0 = time.perf_counter()
    filled = filler.store()
    total = time.perf_counter() - t0
    # libyaml on the same texts, and the documents compared
    cload = getattr(yaml, "CSafeLoader", None)
    py_s, c_s, equal = 0.0, None, None
    start = time.perf_counter()
    py_docs = [yaml.load(text, Loader=yaml.SafeLoader) for text in texts]  # noqa: S506
    py_s = time.perf_counter() - start
    if cload is not None:
        start = time.perf_counter()
        c_docs = [yaml.load(text, Loader=cload) for text in texts]  # noqa: S506
        c_s = time.perf_counter() - start
        equal = py_docs == c_docs
    build = split["import_file"] - split["yaml_parse"] - split["identify"]
    eager = dict(split)
    lazy: dict[str, float] = {}
    if hasattr(legacy, "available_parts"):  # from E0: the installation store's open and reads
        split.update(read_hash=0.0, yaml_parse=0.0, identify=0.0, import_file=0.0)
        files_before = len(texts)
        start = time.perf_counter()
        opened = stack.LegacyStore.by_digest(legacy.available_parts).store()
        lazy["open_s"] = time.perf_counter() - start
        for profile in ("x08", "s05"):
            (entry,) = [e for e in legacy.committed_index()["files"] if e["profile"] == profile]
            start = time.perf_counter()
            opened.record(entry["records"][0]["sha256"])
            lazy[f"first_read_{profile}_s"] = time.perf_counter() - start
        lazy.update({f"lazy_{k}_s": v for k, v in split.items()})
        del texts[files_before:]  # the lazy open read them again
    return {
        "lazy": {k: round(v, 4) for k, v in lazy.items()},
        "registry_build_s_outside": round(registry_s, 4),
        "files": len(texts),
        "bytes": sum(len(t.encode()) for t in texts),
        "records_loaded": len(filled.objects()),
        "fill_total_s": round(total, 4),
        "read_hash_s": round(eager["read_hash"], 4),
        "yaml_parse_s": round(eager["yaml_parse"], 4),
        "object_build_mapping_s": round(build, 4),
        "object_build_identify_s": round(eager["identify"], 4),
        "store_add_s": round(added["s"], 4),
        "store_add_n": added["n"],
        "other_s": round(total - eager["read_hash"] - eager["import_file"] - added["s"], 4),
        "reparse_python_safeloader_s": round(py_s, 4),
        "reparse_libyaml_csafeloader_s": None if c_s is None else round(c_s, 4),
        "libyaml_documents_equal": equal,
    }


def reads(fixture: str) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from benchmarks.perf.fixtures import BUILDERS, sha256_json
    from benchmarks.perf.run import child_setup

    with tempfile.TemporaryDirectory() as work:
        project = Path(work) / "project"
        spec = {
            "row": fixture,
            "project": str(project),
            "change_set_sha256": sha256_json(BUILDERS[fixture]()),
        }
        revision = child_setup(spec)["revision_id"]
        found = _python(__file__, "_reads_child", str(project), revision).stdout
    return {"fixture": fixture, **json.loads(found)}


def _reads_child(project: str, revision: str) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from benchmarks.perf.run import _cli_solve
    from openflowsheet.records.store import RecordStore

    seen: dict[str, set[str]] = {"record": set(), "object_bytes": set()}
    lookups = {"n": 0}
    legacy_ids: set[int] = set()
    original: dict[str, Callable[..., Any]] = {
        "record": RecordStore.record,
        "object_bytes": RecordStore.object_bytes,
        "shas_for": RecordStore.shas_for,
    }

    def wrap(name: str) -> Any:
        def wrapped(self: Any, *arguments: Any, **keywords: Any) -> Any:
            if self.root is None:
                legacy_ids.add(id(self))
                if name == "shas_for":
                    lookups["n"] += 1
                else:
                    seen[name].add(arguments[0])
            return original[name](self, *arguments, **keywords)

        return wrapped

    for name in original:
        setattr(RecordStore, name, wrap(name))
    response = _cli_solve(Path(project), revision)
    from openflowsheet.records.stack import INSTALLATION_LEGACY

    filled = INSTALLATION_LEGACY._store
    heavy = list(sys.modules)
    return {
        "watched_loaded_after_solve": sorted(
            {w for w in WATCHED if any(n == w or n.startswith(w + ".") for n in heavy)}
        ),
        "outcome": response.get("outcome"),
        "legacy_filled": filled is not None,
        "records_loaded": None if filled is None else len(filled.objects()),
        "distinct_read_by_record": len(seen["record"]),
        "distinct_read_by_object_bytes": len(seen["object_bytes"]),
        "distinct_read_any": len(seen["record"] | seen["object_bytes"]),
        "files_of_reads": _files_of(seen["record"] | seen["object_bytes"]),
        "shas_for_lookups": lookups["n"],
        "in_memory_stores": len(legacy_ids),
    }


def _files_of(shas: set[str]) -> dict[str, int]:
    """Per legacy file holding a read SHA: the file's record count (the parse unit)."""
    from openflowsheet.records.importers.legacy import committed_index

    found = {}
    for entry in committed_index()["files"]:
        if shas & {record["sha256"] for record in entry["records"]}:
            found[entry["path"]] = len(entry["records"])
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("what", choices=("importtime", "store", "reads", "_store", "_reads_child"))
    parser.add_argument("rest", nargs="*")
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--fixture", default="F5")
    arguments = parser.parse_args(argv)
    if arguments.what == "importtime":
        result = importtime(arguments.top)
    elif arguments.what == "store":
        result = json.loads(_python(__file__, "_store").stdout)
    elif arguments.what == "_store":
        result = store()
    elif arguments.what == "reads":
        result = reads(arguments.fixture)
    else:
        result = _reads_child(*arguments.rest)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
