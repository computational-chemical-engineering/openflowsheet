"""LINE07 PERF-2b: the cross-revision reconstruction proof for P1's identity (codex PERF-2-RES).

    python benchmarks/perf/reconstruct.py --prepare --regenerated P0_DIR HEAD_DIR [--pack DIR]
    python benchmarks/perf/reconstruct.py --check [--pack DIR] [--controls] [--causality]
    python benchmarks/perf/reconstruct.py --write-listing PATH [--pack DIR]
    python benchmarks/perf/reconstruct.py --extract DIR   (the committed archive's pack: DIR/pack)

PERF-2 found P1's runs (count-run3 at `HEAD_SHA`) equal to P0's (count-run1 at `P0_SHA`) in `x`,
checks and statuses, and their certificate and structural digests moved on every v2-compiled row.
The strict judge (`run.py --identity`) keeps failing on that raw drift. This proof is separate and
reversible, never a mask. Per affected row it

1. validates the preimages: each bundle by `run.bundle_v2.verify_bundle` and its manifest's
   structural digest against the sample's; each certificate preimage (regenerated at the pinned
   SHA by `regenerate.py`, since the bundle's canonical JSON spells `1.0` as `1` and is not the
   sample digest's preimage) by its SHA, the sample's `x` and certificate digests and the bundle's
   certificate bytes;
2. pins every differing leaf (file, path, object id, before, after) and refuses any leaf outside
   the registered moves: `compiler_sha256` (I4), `cubic.pr-v1`'s `self_sha256` (PERF-2-5's
   registry row), a digest derived only from them (`implementation_sha256`, the data lock, the
   unit declarations, `model_version`, the snapshot, the index), and the manifest's existing
   non-structural members (`run.manifest.NON_STRUCTURAL`);
3. derives the old and the new `compiler_sha256` and `self_sha256` from the sources at the two
   SHAs (`git archive`, `COMPILER_MODULES` read by `ast`) and checks every head value against the
   new ones, and
4. on a copy reverses only those two leaves, recomputes every dependent digest bottom up with the
   production functions (`implementation_sha256`, `data_lock_sha256`, `document_sha256`,
   `v2_model_version`, `snapshot_document`, `RunManifestV2`, `file_sha256`), and requires the exact
   P0 certificate and structural digests, P0's data lock, structure document and declarations, and
   every bundle artifact byte-identical to P0's.

The pack (`--prepare`) holds the preimages under `evidence/**/artifacts/` (not committed); its
archive is committed (`PACK_ARCHIVE`, sha256 pinned; PERF-2e); `--extract DIR` restores it safely.
The pack must hold exactly the required preimages and bundles on both sides (`required_sets`, from
`protocol.json` and each sample's role; codex PERF-2b-RES): a missing or an extra one fails.
`--controls` runs PERF-2-RES 1's five negative controls and PERF-2b-RES's `missing_bundle` (each
must make the proof fail);
`--causality` shows which structural members each move alone reaches (PERF-2-RES 2).
"""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from openflowsheet.canonical import canonical_json, document_sha256, file_sha256  # noqa: E402
from openflowsheet.compile.structure_v2 import compiler_sha256, v2_model_version  # noqa: E402
from openflowsheet.records.lock import data_lock_sha256  # noqa: E402
from openflowsheet.registry.descriptor import Registered, descriptor_sha256  # noqa: E402
from openflowsheet.registry.selfhash import implementation_sha256, self_sha256  # noqa: E402
from openflowsheet.registry.snapshot import (  # noqa: E402
    Quarantine,
    registry_sha256,
    snapshot_document,
)
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.run.bundle import read_manifest as read_v1  # noqa: E402
from openflowsheet.run.bundle import verify_bundle as verify_v1  # noqa: E402
from openflowsheet.run.bundle_v2 import read_manifest, verify_bundle  # noqa: E402
from openflowsheet.run.manifest import NON_STRUCTURAL  # noqa: E402
from openflowsheet.run.manifest_v2 import RunManifestV2  # noqa: E402

P0_SHA: Final = "8e405f27aebd7578f06943946667dde21b50897f"
HEAD_SHA: Final = "3e5620f198fcae1df18317366b8577fdefd1cc15"
EVIDENCE: Final = ROOT / "evidence/PERF"
P0_SAMPLES: Final = EVIDENCE / P0_SHA / "count-run1/samples.jsonl"
HEAD_SAMPLES: Final = EVIDENCE / HEAD_SHA / "count-run3/samples.jsonl"
PROTOCOL: Final = ROOT / "benchmarks/perf/protocol.json"
#: Every P0 set (gate P0's identity inputs): each bundle they name is validated in `--prepare`.
P0_SETS: Final = (
    EVIDENCE / "cd25661405d87b939a4a1d84e69dd4631e8ba695/samples.jsonl",
    *(
        EVIDENCE / P0_SHA / name / "samples.jsonl"
        for name in ("timing-smoke", "count-run1", "count-run2", "profile-run2", "timing-run1")
    ),
    EVIDENCE / "d735a8983659/timing-run2/samples.jsonl",
)
DEFAULT_PACK: Final = EVIDENCE / HEAD_SHA / "reconstruct/artifacts/pack"
#: The pack's committed per-file listing (PERF-2d, DECISION PERF-2d-1: taken at 7dc6a820992a);
#: `--check` refuses a pack whose listing differs from it.
PACK_LISTING: Final = EVIDENCE / "7dc6a820992a/reconstruct/pack-listing.json"
#: The pack's archive, committed beside its listing (PERF-2e, codex PERF-2d-RES). DECISION
#: PERF-2d-2's copy outside the repository,
#: `~/.cache/line07/evidence/PERF-2b-pack-ad2d52d8bf66.tar.xz`, holds the same bytes.
#: `--extract` refuses any other bytes.
PACK_ARCHIVE: Final = EVIDENCE / "7dc6a820992a/reconstruct/pack.tar.xz"
PACK_ARCHIVE_SHA256: Final = "e564b4be190c12064132d2d53db459e802d1df7f0d1e57eb1bd44016398b4248"
#: PERF-2-5's registry row: the one extension whose `self_sha256` P1 moved.
METHOD: Final = ("property_method", "cubic.pr-v1", "1.0.0")
COMPILER_SOURCE: Final = ("compiler", "openflowsheet.units_v2")
CERTIFICATE: Final = "artifacts/solution-certificate.json"
SNAPSHOT: Final = "artifacts/registry-snapshot.json"
LOCK: Final = "artifacts/data-lock.json"
MANIFEST: Final = "run-manifest.json"
#: The manifest's existing non-structural scalars (the walls and names two runs differ in).
WALLS: Final = frozenset(NON_STRUCTURAL - {"environment", "artifacts", "bundle_format"})
#: Gate P0 (5)'s F5D pins (PERF-plan §4): the P0 values the reconstruction must reach.
F5D_PINS: Final = (
    "e83e571c6401a135b923ccd44359accd03eb7c893d2ae7f6137fb93801442af1",
    "11543719d3cf2f41082a0b921f26204cd66a5c6c7a6f31bab8e3cb4eb031f63b",
)


def certificate_sha256(document: Any) -> str:
    """`run.py`'s certificate digest of a certificate document (its `as_document()`)."""
    return hashlib.sha256(json.dumps(document, sort_keys=True, default=str).encode()).hexdigest()


def load_samples(path: Path) -> dict[str, dict[str, Any]]:
    """`<fixture>-<kind>-<index>` -> sample; skip rows carry no kind and are left out."""
    found = {}
    for line in path.read_text("utf-8").splitlines():
        sample = json.loads(line)
        if "kind" in sample:
            found[f"{sample['fixture']}-{sample['kind']}-{sample['index']}"] = sample
    return found


# == the sources at a SHA ========================================================================


@dataclass(frozen=True)
class Sources:
    """What a SHA's sources give: the v2 compiler's and `cubic.pr-v1`'s self-hashes, and the
    method's declared module set and `provides` list."""

    sha: str
    compiler: str
    method_self: str
    method_modules: tuple[str, ...] = ()
    method_provides: tuple[str, ...] = ()


def sources_at(sha: str, into: Path) -> Sources:
    """`git archive <sha> src/openflowsheet` into `into`; `COMPILER_MODULES` read from that
    SHA's `structure_v2.py` (by `ast`, never imported) and the method's module set from its
    `methods.json` (with its `provides`), each self-hash by the production function."""
    archive = subprocess.run(
        ["git", "-C", str(ROOT), "archive", sha, "src/openflowsheet"],
        check=True,
        capture_output=True,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(into, filter="data")
    root = into / "src"
    tree = ast.parse((root / "openflowsheet/compile/structure_v2.py").read_text("utf-8"))
    modules: tuple[str, ...] = ()
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "COMPILER_MODULES":
            assert node.value is not None
            modules = tuple(ast.literal_eval(node.value))
    assert modules, f"no COMPILER_MODULES at {sha}"
    methods = json.loads((root / "openflowsheet/registry/builtin/methods.json").read_text("utf-8"))
    (method,) = [m for m in methods if (m["kind"], m["id"], m["version"]) == METHOD]
    declared = method["implementation"]["modules"]
    compiler = compiler_sha256(modules, root)
    provides = tuple(method["provides"])
    return Sources(sha, compiler, self_sha256(root, declared), tuple(declared), provides)


# == leaves ======================================================================================


def leaves(node: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[tuple[Any, ...], Any]]:
    if isinstance(node, dict):
        for key in node:
            yield from leaves(node[key], (*path, key))
    elif isinstance(node, list):
        for index, item in enumerate(node):
            yield from leaves(item, (*path, index))
    else:
        yield path, node


def json_files(directory: Path) -> dict[str, Any]:
    return {
        path.relative_to(directory).as_posix(): json.loads(path.read_text("utf-8"))
        for path in sorted(directory.rglob("*.json"))
    }


@dataclass(frozen=True)
class Leaf:
    file: str
    path: tuple[Any, ...]
    object_id: str
    before: Any
    after: Any
    move: str | None

    def text(self) -> str:
        return (
            f"{self.file}:{'/'.join(map(str, self.path))}[{self.object_id}] "
            f"{str(self.before)[:16]}->{str(self.after)[:16]} ({self.move})"
        )


def _row_is_method(row: Any) -> bool:
    if isinstance(row, list):
        return tuple(row[:3]) == METHOD
    return isinstance(row, dict) and (
        (row.get("kind"), row.get("id"), row.get("version")) == METHOD
        or (row.get("method"), row.get("version")) == METHOD[1:]
    )


def _rows(path: tuple[Any, ...], before: Any, after: Any, depth: int) -> list[Any]:
    """The objects at `path[:depth]` on both sides (none when the path is not longer)."""
    if len(path) <= depth:
        return []
    found = []
    for document in (before, after):
        for step in path[:depth]:
            document = document[step]
        found.append(document)
    return found


def classify(file: str, path: tuple[Any, ...], before: Any, after: Any) -> tuple[str, str | None]:
    """(object id, registered move or None) of one differing leaf; `before`/`after` are the two
    whole documents. A row's identity (the method, a source's role and id, a declaration's
    instance) must be the same on both sides."""
    method = "/".join(METHOD[1:])
    rows = _rows(path, before, after, 2)
    is_method = len(rows) == 2 and all(_row_is_method(row) for row in rows)
    if path == ("model_version",) and file in (CERTIFICATE, MANIFEST, "certificate"):
        return "-", "model_version"
    if file == SNAPSHOT and path == ("registry_sha256",):
        return "-", "derived"
    if file == SNAPSHOT and is_method and path[0] == "extensions" and path[2:] == ("self_sha256",):
        return method, "registry_row"
    if file in (LOCK, "data_lock") and is_method and path[0] == "methods":
        if path[2:] == ("implementation_sha256",):
            return method, "derived"
    if file == "structure" and rows and path[0] == "sources" and path[2:] == (2,):
        old, new = rows
        if old[:2] == new[:2] and tuple(old[:2]) == COMPILER_SOURCE:
            return "compiler", "compiler_sha256"
        if old[:2] == new[:2] and old[0] in ("data_lock", "unit"):
            return f"{old[0]}:{old[1]}", "derived"
    if file == "declarations" and path[1:2] == ("sides",) and path[3:] == ("method_set_sha256",):
        instances = [document[path[0]]["instance"] for document in (before, after)]
        if instances[0] == instances[1]:
            return f"unit:{instances[0]}", "derived"
    if file == MANIFEST:
        if is_method and path[0] == "extensions_used" and path[2:] == (4,):
            return method, "registry_row"
        if path in (("data_lock_sha256",), ("structural_sha256",), ("manifest_sha256",)):
            return "-", "derived"
        if path[:2] == ("environment", "registry") and len(path) == 3:
            return "-", "derived"
        if path[0] == "artifacts" and path[1:] in [
            (n[10:],) for n in (CERTIFICATE, SNAPSHOT, LOCK)
        ]:
            return "-", "derived"
        if len(path) == 1 and path[0] in WALLS:
            return "-", "non_structural"
    return "-", None


def diff(before: Mapping[str, Any], after: Mapping[str, Any]) -> list[Leaf]:
    """Every differing leaf of two document maps (a missing file or leaf is unregistered; a
    leaf's type is part of its value: `1.0` is not `1`)."""
    found = []
    for name in sorted(set(before) | set(after)):
        if name not in before or name not in after:
            found.append(Leaf(name, (), "-", name in before, name in after, None))
            continue
        old, new = dict(leaves(before[name])), dict(leaves(after[name]))
        for path in sorted(set(old) | set(new), key=repr):
            if path not in old or path not in new:
                found.append(Leaf(name, path, "-", old.get(path), new.get(path), None))
            elif old[path] != new[path] or type(old[path]) is not type(new[path]):
                object_id, move = classify(name, path, before[name], after[name])
                found.append(Leaf(name, path, object_id, old[path], new[path], move))
    return found


# == the production chain ========================================================================


def _registered(row: Mapping[str, Any]) -> Registered:
    return Registered(
        document={key: row[key] for key in ("kind", "id", "version", "status")},
        descriptor_sha256=row["descriptor_sha256"],
        self_sha256=row["self_sha256"],
        origin=row["origin"],
        distribution=row["distribution"],
        distribution_version=row["distribution_version"],
        entry_point=row["entry_point"],
        effective_status=row["effective_status"],
        evidence_class=row["evidence_class"],
        stability=row["stability"],
    )


def snapshot_again(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """D10's snapshot of the snapshot's own rows by `snapshot_document` (`registry_sha256`
    recomputed)."""
    quarantined = [
        Quarantine(
            q["distribution"],
            q["distribution_version"],
            q["entry_point"],
            Coded(q["code"], q["params"]),
        )
        for q in snapshot["quarantined"]
    ]
    return snapshot_document([_registered(row) for row in snapshot["extensions"]], quarantined)


def _method_rows(document: Mapping[str, Any], key: str) -> list[Any]:
    return [row for row in document.get(key, []) if _row_is_method(row)]


def _source(structure: Mapping[str, Any], role: str, identifier: str = "") -> str:
    (sha,) = [s[2] for s in structure["sources"] if (s[0], s[1]) == (role, identifier)]
    return str(sha)


@dataclass
class Compiled:
    """A run's compile-side documents (its data lock, structure document v2 and unit
    declarations) and `cubic.pr-v1`'s `descriptor_sha256`."""

    lock: dict[str, Any]
    structure: dict[str, Any]
    declarations: list[dict[str, Any]]
    descriptor: str

    @classmethod
    def of(cls, preimage: Mapping[str, Any]) -> Compiled:
        return cls(
            copy.deepcopy(preimage["data_lock"]),
            copy.deepcopy(preimage["structure"]),
            copy.deepcopy(preimage["declarations"]),
            preimage["descriptor_sha256"],
        )

    def model_version(self) -> str:
        return v2_model_version(_source(self.structure, "configuration"), self.structure)

    def head_failures(self, new: Sources) -> list[str]:
        """Every head value against its derivation from the head sources."""
        failures = []
        implementation = implementation_sha256(self.descriptor, new.method_self)
        rows = _method_rows(self.lock, "methods")
        if any(row["implementation_sha256"] != implementation for row in rows):
            failures.append("data lock implementation_sha256 is not the head sources'")
        if _source(self.structure, *COMPILER_SOURCE) != new.compiler:
            failures.append("structure compiler source is not the head sources'")
        if _source(self.structure, "data_lock") != data_lock_sha256(self.lock):
            failures.append("structure data_lock source is not the lock's")
        for declaration in self.declarations:
            unit = _source(self.structure, "unit", declaration["instance"])
            if unit != document_sha256(declaration):
                failures.append(f"unit {declaration['instance']} source is not its declaration's")
        return failures

    def reverse(self, method_self: str, compiler: str, head_self: str) -> str:
        """`method_self` and `compiler` in place of the head's, every digest derived from them
        recomputed bottom up; returns the `model_version` they give."""
        head = implementation_sha256(self.descriptor, head_self)
        implementation = implementation_sha256(self.descriptor, method_self)
        for row in _method_rows(self.lock, "methods"):
            row["implementation_sha256"] = implementation
        for declaration in self.declarations:
            for side in declaration["sides"]:
                if side["method_set_sha256"] == head:
                    side["method_set_sha256"] = implementation
        units = {d["instance"]: document_sha256(d) for d in self.declarations}
        for source in self.structure["sources"]:
            if tuple(source[:2]) == COMPILER_SOURCE:
                source[2] = compiler
            elif tuple(source[:2]) == ("data_lock", ""):
                source[2] = data_lock_sha256(self.lock)
            elif source[0] == "unit":
                source[2] = units[source[1]]
        return self.model_version()


def reverse_bundle(
    directory: Path,
    compiled: Compiled,
    method_self: str,
    compiler: str,
    head_self: str,
    stale: frozenset[str] = frozenset(),
) -> None:
    """The bundle in `directory` with the two leaves reversed and every derived digest, artifact
    and the manifest recomputed by the production functions and written as canonical JSON (the
    bundle writer's bytes). `stale` may name `data_lock_sha256`: the manifest's is then left as it
    was (the stale-derived-hash control)."""
    files = json_files(directory)
    version = compiled.reverse(method_self, compiler, head_self)
    for row in _method_rows(files[SNAPSHOT], "extensions"):
        row["self_sha256"] = method_self
    for row in _method_rows(files[MANIFEST], "extensions_used"):
        row[4] = method_self
    files[SNAPSHOT] = snapshot_again(files[SNAPSHOT])
    files[LOCK] = compiled.lock
    files[CERTIFICATE]["model_version"] = version
    for name in (CERTIFICATE, SNAPSHOT, LOCK):
        (directory / name).write_bytes(canonical_json(files[name]))
    manifest = files[MANIFEST]
    manifest["model_version"] = version
    if "data_lock_sha256" not in stale:
        manifest["data_lock_sha256"] = data_lock_sha256(compiled.lock)
    manifest["environment"]["registry"] = {
        "registry_sha256": files[SNAPSHOT]["registry_sha256"],
        "snapshot_sha256": file_sha256(directory / SNAPSHOT),
    }
    for name in (CERTIFICATE, SNAPSHOT, LOCK):
        manifest["artifacts"][name[10:]] = file_sha256(directory / name)
    rebuilt = RunManifestV2.from_document(manifest).as_document()
    (directory / MANIFEST).write_bytes(canonical_json(rebuilt))


# == the proof ===================================================================================


@dataclass
class Verdict:
    lines: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    reversed: list[str] = field(default_factory=list)

    def fail(self, why: str) -> None:
        self.failures.append(why)

    @property
    def ok(self) -> bool:
        return not self.failures


def affected(p0: Mapping[str, Any], head: Mapping[str, Any], verdict: Verdict) -> list[str]:
    """Keys whose certificate or structural digest moved; every other field must be equal."""
    if set(p0) != set(head):
        verdict.fail(f"sample keys differ: {sorted(set(p0) ^ set(head))}")
    keys = []
    for key in sorted(set(p0) & set(head)):
        a, b = p0[key], head[key]
        for name in ("x_sha256", "checks_sha256", "outcome", "verification_status", "refusal_code"):
            if a.get(name) != b.get(name):
                verdict.fail(f"STOP {key}: {name} differs")
        if any(a.get(n) != b.get(n) for n in ("certificate_sha256", "structural_sha256")):
            keys.append(key)
    return keys


def _registered_leaves(key: str, found: list[Leaf], verdict: Verdict) -> Counter[str]:
    for leaf in found:
        if leaf.move is None:
            verdict.fail(f"STOP {key}: unregistered leaf {leaf.text()}")
        elif leaf.move != "non_structural":
            verdict.reversed.append(f"{key} {leaf.text()}")
    return Counter(str(leaf.move) for leaf in found if leaf.move != "non_structural")


def prove_certificate(
    key: str,
    pack: Path,
    samples: tuple[Mapping[str, Any], Mapping[str, Any]],
    sources: tuple[Sources, Sources],
    verdict: Verdict,
) -> str:
    """The certificate side of one row; returns its report fragment."""
    (old, new), documents = sources, {}
    for side, sample, sha in (("p0", samples[0], P0_SHA), ("head", samples[1], HEAD_SHA)):
        preimage = json.loads((pack / side / key / "preimage.json").read_text("utf-8"))
        text = preimage["certificate_text"]
        certificate = json.loads(text)
        held = {
            "regenerated at the pinned SHA": preimage["root_git"] == sha,
            "x is the sample's": preimage["x_sha256"] == sample["x_sha256"],
            "text is the sample's": hashlib.sha256(text.encode()).hexdigest()
            == sample["certificate_sha256"]
            == certificate_sha256(certificate),
            "model_version is the compile's": certificate["model_version"]
            == preimage["model_version"]
            == Compiled.of(preimage).model_version(),
        }
        bundle = pack / side / key / "bundle"
        if bundle.is_dir():
            held["the bundle's certificate bytes"] = (
                canonical_json(certificate) == (bundle / CERTIFICATE).read_bytes()
            )
            held["the bundle's data lock"] = (
                json.loads((bundle / LOCK).read_text("utf-8")) == preimage["data_lock"]
            )
        for name, ok in held.items():
            if not ok:
                verdict.fail(f"{key} {side} preimage: {name} fails")
        documents[side] = preimage | {"certificate": certificate}
    before, after = documents["p0"], documents["head"]
    if key.startswith("F5D-") and (before["x_sha256"], before["certificate_sha256"]) != F5D_PINS:
        verdict.fail(f"{key}: P0 preimage is not the §4 pins")
    if before["descriptor_sha256"] != after["descriptor_sha256"]:
        verdict.fail(f"STOP {key}: {METHOD[1]} descriptor_sha256 differs")
    parts = ("certificate", "data_lock", "structure", "declarations")
    moves = _registered_leaves(
        key, diff({p: before[p] for p in parts}, {p: after[p] for p in parts}), verdict
    )
    compiled = Compiled.of(after)
    for failure in compiled.head_failures(new):
        verdict.fail(f"{key} head: {failure}")
    certificate = copy.deepcopy(after["certificate"])
    certificate["model_version"] = compiled.reverse(old.method_self, old.compiler, new.method_self)
    digest = certificate_sha256(certificate)
    exact = (
        compiled.lock == before["data_lock"]
        and compiled.structure == before["structure"]
        and compiled.declarations == before["declarations"]
    )
    reached = digest == samples[0]["certificate_sha256"] and exact
    if not reached:
        verdict.fail(f"{key}: certificate reconstruction misses P0 ({digest[:12]}, exact={exact})")
    moved = " ".join(f"{m}={n}" for m, n in sorted(moves.items()))
    return f"cert[{moved}]={digest[:12]} {'REPRODUCED' if reached else 'MISS'}"


def prove_structural(
    key: str,
    pack: Path,
    samples: tuple[Mapping[str, Any], Mapping[str, Any]],
    sources: tuple[Sources, Sources],
    stale: frozenset[str],
    verdict: Verdict,
) -> str:
    """The bundle side of one row; returns its report fragment."""
    old, new = sources
    p0_bundle, head_bundle = pack / "p0" / key / "bundle", pack / "head" / key / "bundle"
    for side, bundle, sample in (("p0", p0_bundle, samples[0]), ("head", head_bundle, samples[1])):
        integrity = verify_bundle(bundle)
        if not integrity.ok:
            verdict.fail(f"{key} {side} bundle integrity: {integrity.as_document()}")
            return "bundle=INVALID"
        structural = read_manifest(bundle)[0].structural_sha256
        if sample.get("structural_sha256") not in (None, structural):
            verdict.fail(f"{key} {side} bundle: structural is not the sample's")
    before, after = json_files(p0_bundle), json_files(head_bundle)
    moves = _registered_leaves(key, diff(before, after), verdict)
    snapshot = after[SNAPSHOT]
    if [r["self_sha256"] for r in _method_rows(snapshot, "extensions")] != [new.method_self]:
        verdict.fail(f"{key} head: snapshot {METHOD[1]} self_sha256 is not the head sources'")
    if snapshot_again(snapshot) != snapshot:
        verdict.fail(f"{key} head: snapshot is not snapshot_document of its rows")
    head = json.loads((pack / "head" / key / "preimage.json").read_text("utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "bundle"
        shutil.copytree(head_bundle, work)
        reverse_bundle(
            work, Compiled.of(head), old.method_self, old.compiler, new.method_self, stale
        )
        integrity = verify_bundle(work)
        structural = read_manifest(work)[0].structural_sha256 if integrity.ok else "-" * 12
        identical = all(
            (work / name).read_bytes() == (p0_bundle / name).read_bytes()
            for name in before
            if name != MANIFEST
        )
        residue = [
            leaf.text()
            for leaf in diff(before, json_files(work))
            if leaf.move != "non_structural"
            and (leaf.file, leaf.path) != (MANIFEST, ("manifest_sha256",))
        ]
    target = read_manifest(p0_bundle)[0].structural_sha256
    reached = integrity.ok and structural == target and identical and not residue
    if not reached:
        verdict.fail(
            f"{key}: bundle reconstruction misses P0 (integrity={integrity.ok} structural="
            f"{structural[:12]} vs {target[:12]} identical={identical} residue={residue[:2]})"
        )
    moved = " ".join(f"{m}={n}" for m, n in sorted(moves.items()))
    return f"bundle[{moved}] structural={structural[:12]} {'REPRODUCED' if reached else 'MISS'}"


#: A negative control: rewrites the pack copy before the proof and returns `stale`.
Perturbation = Callable[[Path], frozenset[str]]


def required_sets(
    protocol: Mapping[str, Any], samples: Mapping[str, Mapping[str, Any]]
) -> tuple[frozenset[str], frozenset[str]]:
    """The certificate preimages and the bundles the pack must hold (codex PERF-2b-RES), from
    `protocol.json` and each sample's role, never from the pack: a certificate for every sample
    of a `v2_compiled` fixture (the compiler move reaches every v2 compile), a bundle for those
    whose fixture's route is public (a job writes the bundle; a replay's is its rerun's, though
    its sample carries no structural digest). F5D's direct route writes none."""
    fixtures = {
        row: fixture
        for fixture in protocol["fixtures"]
        for row in fixture.get("rows") or [fixture["id"]]
    }
    certificates = frozenset(
        key
        for key, sample in samples.items()
        if fixtures[sample["fixture"]].get("solve_path") == "v2_compiled"
    )
    bundles = frozenset(
        key
        for key in certificates
        if str(fixtures[samples[key]["fixture"]]["route"]).startswith("public")
    )
    return certificates, bundles


def check_pack(
    pack: Path, certificates: frozenset[str], bundles: frozenset[str], verdict: Verdict
) -> None:
    """Exactly the required preimages and bundles on both sides, nothing else in the pack: a
    missing or an extra one is a failure, never a skipped row."""
    extra_top = sorted(p.name for p in pack.iterdir() if p.name not in ("p0", "head"))
    if extra_top:
        verdict.fail(f"pack: extra entries {extra_top}")
    for side in ("p0", "head"):
        rows = {p.name: p for p in (pack / side).iterdir()} if (pack / side).is_dir() else {}
        preimages = {k for k, p in rows.items() if (p / "preimage.json").is_file()}
        held = {k for k, p in rows.items() if (p / "bundle").is_dir()}
        for what, found, required in (
            ("preimage", preimages, certificates),
            ("bundle", held, bundles),
        ):
            if found != required:
                verdict.fail(
                    f"pack {side}: {what} set is not the required one "
                    f"(missing={sorted(required - found)} extra={sorted(found - required)})"
                )
        for key, row in sorted(rows.items()):
            names = [p.name for p in row.iterdir()] if row.is_dir() else [key]
            stray = sorted(n for n in names if n not in ("preimage.json", "bundle"))
            if stray:
                verdict.fail(f"pack {side} {key}: extra entries {stray}")


def prove(pack: Path, perturbation: Perturbation | None = None) -> Verdict:
    verdict = Verdict()
    p0, head = load_samples(P0_SAMPLES), load_samples(HEAD_SAMPLES)
    keys = affected(p0, head, verdict)
    protocol = json.loads(PROTOCOL.read_text("utf-8"))
    required = required_sets(protocol, head)
    if required != required_sets(protocol, p0):
        verdict.fail("STOP the required sets differ between P0 and the head")
    certificates, bundles = required
    if set(keys) != certificates:
        verdict.fail(
            f"STOP the affected rows are not the required certificates "
            f"({sorted(set(keys) ^ certificates)})"
        )
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        sources = (sources_at(P0_SHA, work / "p0"), sources_at(HEAD_SHA, work / "head"))
        verdict.lines.append(
            f"sources compiler_sha256 {sources[0].compiler[:12]} -> {sources[1].compiler[:12]}; "
            f"{METHOD[1]} self_sha256 {sources[0].method_self[:12]} -> "
            f"{sources[1].method_self[:12]}"
        )
        stale: frozenset[str] = frozenset()
        if perturbation is not None:
            shutil.copytree(pack, work / "pack")
            pack = work / "pack"
            stale = perturbation(pack)
        check_pack(pack, certificates, bundles, verdict)
        for key in keys:
            if not all((pack / side / key / "preimage.json").is_file() for side in ("p0", "head")):
                verdict.fail(f"{key}: no preimage in the pack (a missing row)")
                continue
            pair = (p0[key], head[key])
            line = f"{key} " + prove_certificate(key, pack, pair, sources, verdict)
            if key in bundles:
                if all((pack / side / key / "bundle").is_dir() for side in ("p0", "head")):
                    line += " " + prove_structural(key, pack, pair, sources, stale, verdict)
                else:
                    line += " bundle=MISSING"
            verdict.lines.append(line)
    rows = Counter(key.split("-")[0] for key in keys)
    verdict.lines.append(
        f"{'PASS' if verdict.ok else 'FAIL'} reconstruction affected={len(keys)} "
        + " ".join(f"{k}={n}" for k, n in sorted(rows.items()))
        + f" required={len(certificates)}/{len(bundles)}"
        + f" reversed_leaves={len(verdict.reversed)} failures={len(verdict.failures)}"
    )
    return verdict


def causality(pack: Path, sources: tuple[Sources, Sources]) -> list[str]:
    """PERF-2-RES 2's structural causality per bundle row: the structural members the registry
    move alone reaches (only `cubic.pr-v1`'s `self_sha256` reversed) and the compiler move alone
    reaches (only `compiler_sha256` reversed), against the head's structural document, and whether
    that one reversal reaches P0's structural digest."""
    old, new = sources
    lines = []
    for head in sorted((pack / "head").iterdir()):
        if not (head / "bundle").is_dir():
            continue
        target = read_manifest(pack / "p0" / head.name / "bundle")[0].structural_sha256
        base = read_manifest(head / "bundle")[0].structural_document
        preimage = json.loads((head / "preimage.json").read_text("utf-8"))
        found = []
        for move, method_self, compiler in (
            ("registry", old.method_self, new.compiler),
            ("compiler", new.method_self, old.compiler),
        ):
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp) / "bundle"
                shutil.copytree(head / "bundle", work)
                reverse_bundle(work, Compiled.of(preimage), method_self, compiler, new.method_self)
                manifest = read_manifest(work)[0]
            document = manifest.structural_document
            moved = sorted(k for k in base if base[k] != document.get(k))
            reached = "=P0" if manifest.structural_sha256 == target else "!=P0"
            found.append(f"{move}_only={','.join(moved) or '-'}({reached})")
        lines.append(f"causality {head.name} " + " ".join(found))
    return lines


# == negative controls (PERF-2-RES 1) ============================================================


def _head(pack: Path, key: str) -> Path:
    return pack / "head" / key


def _rewrite(bundle: Path, name: str, edit: Callable[[dict[str, Any]], None]) -> None:
    """One head artifact edited and the bundle kept self-consistent (index and manifest rehashed:
    the careful forger)."""
    document = json.loads((bundle / name).read_text("utf-8"))
    edit(document)
    if name == SNAPSHOT:
        document = snapshot_again(document)
    (bundle / name).write_bytes(canonical_json(document))
    manifest = json.loads((bundle / MANIFEST).read_text("utf-8"))
    manifest["artifacts"][name[10:]] = file_sha256(bundle / name)
    if name == SNAPSHOT:
        manifest["environment"]["registry"] = {
            "registry_sha256": document["registry_sha256"],
            "snapshot_sha256": file_sha256(bundle / name),
        }
    if name == CERTIFICATE:
        manifest["model_version"] = document["model_version"]
    rebuilt = RunManifestV2.from_document(manifest).as_document()
    (bundle / MANIFEST).write_bytes(canonical_json(rebuilt))


def control_tolerance(pack: Path) -> frozenset[str]:
    """F5D's head certificate with one check's tolerance doubled (no bundle: the preimage)."""
    path = _head(pack, "F5D-cold-1") / "preimage.json"
    preimage = json.loads(path.read_text("utf-8"))
    certificate = json.loads(preimage["certificate_text"])
    check = next(c for c in certificate["checks"] if isinstance(c.get("tolerance"), float))
    check["tolerance"] *= 2.0
    preimage["certificate_text"] = json.dumps(certificate, sort_keys=True, default=str)
    path.write_text(json.dumps(preimage, sort_keys=True), "utf-8")
    return frozenset()


def control_extension_hash(pack: Path) -> frozenset[str]:
    """F5 cold's head snapshot with another extension's `self_sha256` changed."""

    def edit(snapshot: dict[str, Any]) -> None:
        row = next(r for r in snapshot["extensions"] if not _row_is_method(r))
        row["self_sha256"] = "0" * 64

    _rewrite(_head(pack, "F5-cold-1") / "bundle", SNAPSHOT, edit)
    return frozenset()


def control_version(pack: Path) -> frozenset[str]:
    """S1-U10's head bundle carrying a `model_version` no compile derives."""

    def edit(certificate: dict[str, Any]) -> None:
        label = certificate["model_version"].partition("@")[0]
        certificate["model_version"] = f"{label}@{'1' * 64}"

    _rewrite(_head(pack, "S1-U10-cold-1") / "bundle", CERTIFICATE, edit)
    return frozenset()


def control_stale(_pack: Path) -> frozenset[str]:
    """The manifest's `data_lock_sha256` left stale by the reversal."""
    return frozenset({"data_lock_sha256"})


def control_missing_row(pack: Path) -> frozenset[str]:
    """X2 cold's head preimages removed."""
    shutil.rmtree(_head(pack, "X2-cold-1"))
    return frozenset()


def control_missing_bundle(pack: Path) -> frozenset[str]:
    """F1 cold's head bundle moved out of its row, its preimage left (codex PERF-2b-RES)."""
    shutil.move(_head(pack, "F1-cold-1") / "bundle", pack.parent / "F1-cold-1-bundle")
    return frozenset()


CONTROLS: Final[Mapping[str, Perturbation]] = {
    "altered_check_tolerance": control_tolerance,
    "different_extension_hash": control_extension_hash,
    "unregistered_version": control_version,
    "stale_derived_hash": control_stale,
    "missing_row": control_missing_row,
    "missing_bundle": control_missing_bundle,
}


# == the pack ====================================================================================


def bundle_of(sample: Mapping[str, Any]) -> Path | None:
    """The bundle a sample wrote (a replay: its rerun's), from its spec; none for F5D."""
    if sample["fixture"] == "F5D":
        return None
    spec = json.loads(Path(sample["log"]).with_suffix(".spec.json").read_text("utf-8"))
    project = Path(spec["project"])
    if sample["kind"] == "replay":
        (rerun,) = sorted(project.glob("jobs/*/rerun"))
        return rerun
    return project / "jobs" / str(sample["job_id"]) / "bundle"


def prepare(pack: Path, regenerated: tuple[Path, Path]) -> int:
    """The pack from the work directories and `regenerate.py`'s outputs; every bundle the P0
    sets name validated first (v1 or v2, by its own reader)."""
    checked = bad = 0
    for samples in P0_SETS:
        for sample in load_samples(samples).values():
            if sample.get("structural_sha256") is None:
                continue
            bundle = bundle_of(sample)
            assert bundle is not None
            v2 = '"bundle_format"' in (bundle / MANIFEST).read_text("utf-8")
            verify, read = (verify_bundle, read_manifest) if v2 else (verify_v1, read_v1)
            structural = read(bundle)[0].structural_sha256
            ok = verify(bundle).ok and structural == sample["structural_sha256"]
            checked, bad = checked + 1, bad + (not ok)
    print(f"p0 integrity: bundles={checked} failing={bad}")
    if pack.exists():
        shutil.rmtree(pack)
    verdict = Verdict()
    p0, head = load_samples(P0_SAMPLES), load_samples(HEAD_SAMPLES)
    for key in affected(p0, head, verdict):
        for side, sample, directory in (
            ("p0", p0[key], regenerated[0]),
            ("head", head[key], regenerated[1]),
        ):
            target = pack / side / key
            target.mkdir(parents=True)
            shutil.copyfile(directory / f"{key}.json", target / "preimage.json")
            bundle = bundle_of(sample)
            if bundle is not None:
                shutil.copytree(bundle, target / "bundle")
    listing = pack_listing(pack)["listing_sha256"]
    print(f"pack {pack}: keys={len(list(pack.glob('head/*')))} listing_sha256={listing}")
    return 1 if bad or verdict.failures else 0


def extract_pack(
    into: Path, archive: Path = PACK_ARCHIVE, expected_sha256: str = PACK_ARCHIVE_SHA256
) -> Path:
    """The archive's pack extracted into `into` (new or empty), returning `into / "pack"`.
    Refused before anything is written: bytes other than `expected_sha256`, a member outside
    `pack/` (an absolute name, a `..` part), and any member that is not a regular file or a
    directory (a symbolic or hard link, a device)."""
    data = archive.read_bytes()
    found = hashlib.sha256(data).hexdigest()
    if found != expected_sha256:
        raise ValueError(f"archive {archive}: sha256 {found} != pinned {expected_sha256}")
    if into.exists() and (not into.is_dir() or any(into.iterdir())):
        raise ValueError(f"{into} is not a new or empty directory")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as tar:
        members = tar.getmembers()
        for member in members:
            parts = Path(member.name).parts
            if member.name.startswith("/") or ".." in parts or parts[:1] != ("pack",):
                raise ValueError(f"archive member {member.name!r}: outside pack/")
            if not (member.isreg() or member.isdir()):
                raise ValueError(f"archive member {member.name!r}: not a file or a directory")
        into.mkdir(parents=True, exist_ok=True)
        tar.extractall(into, members=members, filter="data")
    return into / "pack"


def listing_sha256(files: Sequence[Mapping[str, Any]]) -> str:
    """The pack's listing digest (PERF-2b's): SHA-256 over `path NUL sha256 LF` per file."""
    return hashlib.sha256(
        b"".join(f"{f['path']}\0{f['sha256']}\n".encode() for f in files)
    ).hexdigest()


def pack_listing(pack: Path) -> dict[str, Any]:
    """Every file of the pack (path, size, sha256), in `listing_sha256`'s order."""
    files = [
        {"path": p.relative_to(pack).as_posix(), "size": p.stat().st_size, "sha256": file_sha256(p)}
        for p in sorted(pack.rglob("*"))
        if p.is_file()
    ]
    return {
        "listing_format": "perf2b-pack-listing-v1",
        "listing_sha256": listing_sha256(files),
        "files": files,
    }


def listing_failures(pack: Path, committed: Path = PACK_LISTING) -> tuple[str, list[str]]:
    """The pack's listing digest and why it is not the committed listing (none when it is)."""
    found = pack_listing(pack)
    if not committed.is_file():
        return found["listing_sha256"], [f"no committed listing at {committed}"]
    expected = json.loads(committed.read_text("utf-8"))
    failures = []
    if listing_sha256(expected["files"]) != expected["listing_sha256"]:
        failures.append("the committed listing's digest is not its entries'")
    if found["listing_sha256"] != expected["listing_sha256"]:
        failures.append(f"listing_sha256 {found['listing_sha256']} != {expected['listing_sha256']}")
    have = {f["path"]: f for f in found["files"]}
    want = {f["path"]: f for f in expected["files"]}
    differing = sorted(p for p in have.keys() | want.keys() if have.get(p) != want.get(p))
    if differing:
        failures.append(f"files differ ({len(differing)}): {differing[:3]}")
    return found["listing_sha256"], failures


# == without_PERF2 (the registry, PERF-2-RES 2) ==================================================


def self_at(into: Path, keys: Iterable[tuple[str, str, str]]) -> dict[tuple[str, str, str], str]:
    """The `self_sha256` of the (kind, id, version) descriptors `keys`, from the sources
    `sources_at` extracted into `into`: each module set read from that SHA's built-in tables,
    each hash by the production function."""
    root = into / "src"
    rows = _rows_at(into)
    found: dict[tuple[str, str, str], str] = {}
    for key in keys:
        (row,) = [r for r in rows if (r["kind"], r["id"], r["version"]) == key]
        found[key] = self_sha256(root, row["implementation"]["modules"])
    return found


def provides_at(
    into: Path, keys: Iterable[tuple[str, str, str]]
) -> dict[tuple[str, str, str], tuple[str, ...]]:
    """The `provides` lists of the (kind, id, version) descriptors `keys`, from the sources
    `sources_at` extracted into `into` (that SHA's built-in tables)."""
    rows = _rows_at(into)
    found: dict[tuple[str, str, str], tuple[str, ...]] = {}
    for key in keys:
        (row,) = [r for r in rows if (r["kind"], r["id"], r["version"]) == key]
        found[key] = tuple(row["provides"])
    return found


def payloads_at(
    into: Path, keys: Iterable[tuple[str, str, str]]
) -> dict[tuple[str, str, str], dict[str, Any]]:
    """The payloads of the (kind, id, version) descriptors `keys`, as `provides_at`."""
    rows = {(r["kind"], r["id"], r["version"]): r for r in _rows_at(into)}
    return {key: rows[key]["payload"] for key in keys}


def _rows_at(into: Path) -> list[dict[str, Any]]:
    """Every row of the built-in tables in the sources extracted into `into`."""
    return [
        row
        for table in sorted((into / "src/openflowsheet/registry/builtin").glob("*.json"))
        for row in json.loads(table.read_text("utf-8"))
    ]


def _at_p0(
    entry: Registered, old: Sources, modules_moved_by: str | None, provides_moved_by: str | None
) -> Registered:
    """`entry` (the method) with P0's `self_sha256` and, when `modules_moved_by` names the package
    that changed its declared modules after PERF-2, P0's modules, and when `provides_moved_by`
    names the one that changed its `provides`, P0's list; with either, the descriptor digest of
    that document (asserting that each named field differs)."""
    restored = replace(entry, self_sha256=old.method_self)
    if modules_moved_by is None and provides_moved_by is None:
        return restored
    document = copy.deepcopy(dict(entry.document))
    if modules_moved_by is not None:
        modules = list(entry.document["implementation"]["modules"])
        assert old.method_modules and modules != list(old.method_modules), (
            f"{modules_moved_by}: the method's declared module set did not move"
        )
        document["implementation"]["modules"] = list(old.method_modules)
    if provides_moved_by is not None:
        assert old.method_provides and list(entry.document["provides"]) != list(
            old.method_provides
        ), f"{provides_moved_by}: the method's `provides` did not move"
        document["provides"] = list(old.method_provides)
    return replace(restored, document=document, descriptor_sha256=descriptor_sha256(document))


def _with_provides(entry: Registered, provides: tuple[str, ...]) -> Registered:
    """`_with_member` of the `provides` list."""
    return _with_member(entry, "provides", list(provides))


def _with_member(entry: Registered, member: str, value: Any) -> Registered:
    """`entry` with its document's `member` replaced by `value` (asserted to differ) and the
    descriptor digest of that document."""
    document = copy.deepcopy(dict(entry.document))
    assert document[member] != value, f"{entry.id}: a moved `{member}` did not move"
    document[member] = value
    return replace(entry, document=document, descriptor_sha256=descriptor_sha256(document))


def without_perf2(
    old: Sources,
    added: frozenset[tuple[str, str, str]] = frozenset(),
    moved: Mapping[tuple[str, str, str], str] | None = None,
    modules_moved_by: str | None = None,
    provides_moved_by: str | None = None,
    provides_moved: Mapping[tuple[str, str, str], tuple[str, ...]] | None = None,
    payloads_moved: Mapping[tuple[str, str, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The head's built-in registry with only `cubic.pr-v1`'s `self_sha256` restored to the P0
    sources' value: its `registry_sha256` and snapshot, by the production functions. `added`
    names (kind, id, version) descriptors registered after PERF-2 by another package, left out;
    `moved` maps descriptors whose implementation another package changed after PERF-2 to their
    P0 `self_sha256` (`self_at`), restored with the method's. `modules_moved_by` names the package
    that changed the method's declared module set after PERF-2 (PRISMA-WO2 part 2: its import
    closure gained `methods/isotherm.py` and `methods/description.py`): P0's set is restored with
    its `descriptor_sha256`; without it the head's set stays, explicit and load-bearing as `moved`
    (PrISMa review S3). `provides_moved_by` likewise names the package that changed the method's
    `provides` after PERF-2 (W3-S3-WO: `flash:PBETA`, W3 rulings §21): P0's list is restored.
    `provides_moved` maps other descriptors whose `provides` another package changed after
    PERF-2 to their P0 list (`provides_at`; F6GAP GAP-1: `flash:PBETA` on the two delegating
    pure-fluid methods, F6GAP rulings §2.5): restored with its descriptor digest, as `moved`
    restores `self_sha256`. `payloads_moved` does the same for payloads (`payloads_at`; F6-WO7d:
    `heat_ports` and `heat_curve` of the `std.*` units with a duty, ADR 0065 D11)."""
    from openflowsheet.registry import Registry, discovery

    moved = moved or {}
    provides_moved = provides_moved or {}
    payloads_moved = payloads_moved or {}
    registry = Registry.build(builtin_tables=discovery.builtin_tables())
    held = {(e.kind, e.id, e.version) for e in registry.descriptors()}
    assert set(moved) <= held - {METHOD}, "a `moved` id is not held, or is the method"
    assert set(provides_moved) <= held - {METHOD}, "a `provides_moved` id is not held"
    assert set(payloads_moved) <= held - {METHOD}, "a `payloads_moved` id is not held"

    def restored(entry: Registered) -> Registered:
        key = (entry.kind, entry.id, entry.version)
        if key == METHOD:
            return _at_p0(entry, old, modules_moved_by, provides_moved_by)
        if key in moved:
            entry = replace(entry, self_sha256=moved[key])
        if key in provides_moved:
            entry = _with_provides(entry, provides_moved[key])
        if key in payloads_moved:
            entry = _with_member(entry, "payload", payloads_moved[key])
        return entry

    entries = [
        restored(e) for e in registry.descriptors() if (e.kind, e.id, e.version) not in added
    ]
    assert len(entries) == len(registry.descriptors()) - len(added), "an `added` id is not held"
    assert sum((e.kind, e.id, e.version) == METHOD for e in entries) == 1
    return {
        "head_registry_sha256": registry.registry_sha256,
        "registry_sha256": registry_sha256(entries),
        "snapshot": snapshot_document(entries, registry._quarantined),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LINE07 PERF-2b reconstruction proof")
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--regenerated", nargs=2, type=Path, metavar=("P0_DIR", "HEAD_DIR"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--causality", action="store_true")
    parser.add_argument("--write-listing", type=Path, metavar="PATH")
    parser.add_argument(
        "--extract",
        type=Path,
        metavar="DIR",
        help="the committed archive's pack into DIR (new or empty): DIR/pack",
    )
    arguments = parser.parse_args(argv)
    if arguments.extract:
        try:
            pack = extract_pack(arguments.extract)
        except ValueError as error:
            print(f"FAIL extract: {error}")
            return 1
        digest, failures = listing_failures(pack)
        print(
            f"{'PASS' if not failures else 'FAIL'} extract {pack}: "
            f"files={len(pack_listing(pack)['files'])} listing_sha256={digest}"
        )
        return 0 if not failures else 1
    if arguments.prepare:
        if not arguments.regenerated:
            parser.error("--prepare needs --regenerated")
        return prepare(arguments.pack, (arguments.regenerated[0], arguments.regenerated[1]))
    if arguments.write_listing:
        listing = pack_listing(arguments.pack)
        arguments.write_listing.parent.mkdir(parents=True, exist_ok=True)
        arguments.write_listing.write_text(json.dumps(listing, indent=1) + "\n", "utf-8")
        print(
            f"listing {arguments.write_listing}: files={len(listing['files'])} "
            f"listing_sha256={listing['listing_sha256']}"
        )
        return 0
    if not arguments.check:
        parser.error("--prepare, --write-listing or --check")
    if not arguments.pack.is_dir():
        print(
            f"MISSING pack {arguments.pack}: the proof is not reproduced here (extract it with "
            f"--extract DIR from {PACK_ARCHIVE.relative_to(ROOT)}, then --pack DIR/pack)"
        )
        print("FAIL reconstruction: MISSING pack")
        return 1
    archived = file_sha256(PACK_ARCHIVE) if PACK_ARCHIVE.is_file() else None
    print(f"archive_sha256={archived} pinned={'OK' if archived == PACK_ARCHIVE_SHA256 else 'FAIL'}")
    if archived != PACK_ARCHIVE_SHA256:
        print("FAIL reconstruction: the committed archive is not the pinned one")
        return 1
    digest, failures = listing_failures(arguments.pack)
    print(f"listing_sha256={digest} committed={'OK' if not failures else 'FAIL'}")
    if failures:
        print("\n".join(f"  {failure}" for failure in failures))
        print("FAIL reconstruction: the pack is not the committed listing's")
        return 1
    verdict = prove(arguments.pack)
    print("\n".join(verdict.lines[:-1]))
    print("\n".join(f"  reversed {line}" for line in verdict.reversed))
    print("\n".join(f"  {failure}" for failure in verdict.failures))
    print(verdict.lines[-1])
    status = 0 if verdict.ok else 1
    with tempfile.TemporaryDirectory() as tmp:
        sources = (sources_at(P0_SHA, Path(tmp) / "p0"), sources_at(HEAD_SHA, Path(tmp) / "head"))
    restored = without_perf2(sources[0], modules_moved_by="PRISMA-WO2")
    snapshot = hashlib.sha256(canonical_json(restored["snapshot"])).hexdigest()
    print(
        f"without_PERF2 registry_sha256 {restored['head_registry_sha256'][:12]} -> "
        f"{restored['registry_sha256'][:12]} snapshot_sha256 {snapshot[:12]}"
    )
    if arguments.causality:
        print("\n".join(causality(arguments.pack, sources)))
    if arguments.controls:
        caught = []
        for name, control in CONTROLS.items():
            controlled = prove(arguments.pack, control)
            caught.append(not controlled.ok)
            print(
                f"control {name}: {'caught' if not controlled.ok else 'NOT CAUGHT'} "
                f"failures={len(controlled.failures)} first={controlled.failures[:1]}"
            )
        print(f"{'PASS' if all(caught) else 'FAIL'} controls caught={sum(caught)}/{len(caught)}")
        status = status or (0 if all(caught) else 1)
    return status


if __name__ == "__main__":
    sys.exit(main())
