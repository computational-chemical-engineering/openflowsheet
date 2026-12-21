"""F0's re-pin rule (ADR 0080 D4.1 to D4.5): `corpus_identity.py --diff` judges what moved.

`--check` stays the bitwise gate. `--diff` measures the corpus as `--check` does, with each run's
M4 fields kept as raw binary64 (`corpus_identity.m4_fields`), and judges every moved row:

- a hash is equal or moved, never close (D4.1); a moved hash is judged through what it covers;
- M4 (D4.2): reproduced bitwise by a second run in a fresh process (a), discrete results equal (e),
  each numeric field within its drift tolerance of A0 and, where an anchor registers it, within
  the anchor's tolerance (d); A0 and the anchors are `benchmarks/f0/anchors.json` (`f0_anchors.py`);
- M2, M9 (D4.3): each moved term or file explained by a file the change edits; M6 (D4.4);
- M1, M3, M5, M7, M8 are kept exact (D2): a move is a STOP. An M3 row is judged through what it
  covers (D4.1) by D4.4's substitution (F6GAP rulings A1 §9.2, A2 §10, `judge_m3`): the R0
  projection carries two identity strings, its run's `model_version` and `constants_sha256`
  (M2's own terms), and the model_version label at the start of each `plan_id`; with the
  registered strings and label put back it must hash bitwise to the registered
  `artifact_r0_sha256`, and only when the run's M2 row moved and is explained. Its structural
  content stays exact; an M3 move with an unmoved M2 row stays a STOP.

The report is `f0-diff.json` (schema `benchmarks/f0/f0-diff.schema.json`), with one summary line
and the verdict PASS, RE-PIN, INVESTIGATE or STOP (D4.5). "The change" is every file that differs
between a base the report records and the working tree: by default the merge base of HEAD with
`main`, where F0 last passed bitwise, or `--base COMMIT` (docs/POL_DECISIONS.md, POL-fix-1).

The test seam (`OFS_F0_SEAM`, a JSON file of faults) acts in both runs of a `--diff`, the second
one included, since it is read from the environment; a fault may name the process it acts in
(`first`, `second`, `both`). It is for tests only and never set by the gate.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform as host
import struct
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
FORMAT: Final = "f0-diff-v1"
SCHEMA: Final = ROOT / "benchmarks" / "f0" / "f0-diff.schema.json"
ANCHORS: Final = ROOT / "benchmarks" / "f0" / "anchors.json"
SEAM_VARIABLE: Final = "OFS_F0_SEAM"
PROCESS_VARIABLE: Final = "OFS_F0_PROCESS"
VERDICTS: Final = ("PASS", "RE-PIN", "INVESTIGATE", "STOP")
#: D4.2(d): T08-numerical-policy-v2 D2.1's drift tolerance on a solution state.
TAU_DRIFT: Final = 1e-9
#: D4.2(d): s_f = τ_kind / 1e-9 for ADR 0025 D5's kinds. A kind outside the table is compared
#: relative only (s_f = 0).
SCALES: Final[dict[str, float]] = {
    "molar_flow": 31.0,
    "temperature": 1000.0,
    "pressure": 1e7,
    "heat_rate": 1.01e6,
    # ADR 0080 Amendment 1 item 4: ADR 0025 D5's equilibrium-row floor 9.3e-8 (s_f = 93).
    "molar_flow_squared": 93.0,
}
#: D2: the measures kept exact, with the clause that keeps each.
KEPT_EXACT: Final[dict[str, str]] = {
    "M1": "D2.4 exact hash validation",
    "M3": "D2.7 R0 structural projection (OQ-3)",
    "M5": "D2.3 the independent verifier",
    "M7": "D2.2 replay",
    "M8": "D2.6 schema round trips",
}
#: D4.4 with ADR 0080 Amendment 1 item 1: the `_identity` members a substitution may put back,
#: each only when the change edits a file that feeds the provider. `data_sha256` moves with data,
#: outside D4.3 (D4.6). Every other member (provider id, components, reference convention, state
#: definition, accuracy policy, phase signature) is never substituted: its move is a STOP.
M6_SUBSTITUTED: Final = ("implementation_sha256",)
M6_DATA: Final = ("data_sha256",)
#: A flow column's last segments (T02 §6.4's column grammar): component, total and phase flows.
_FLOW_TOTALS: Final = ("N", "L", "V")
_FLOW_GROUPS: Final = ("n", "liq", "vap")


# -- fields and their kinds ----------------------------------------------------------------------


def kind(field: str) -> str | None:
    """ADR 0025 D5's kind of an M4 field, by its id: `<stream>.T`, `.P`, `<unit>.Q`, and the flows
    (`.n.<c>`, `.liq.<c>`, `.vap.<c>`, `.N`, `.L`, `.V`, and the `phase_branch` split flows).
    `None` for any other id: compared relative only, and listed in the report."""
    if field.startswith("phase_branch/"):
        leaf = field.rsplit("/", 1)[1].split("[", 1)[0]
        return "molar_flow" if leaf in ("liquid", "vapor", "liquid_total", "vapor_total") else None
    parts = field.split(".")
    if len(parts) == 2 and parts[1] in ("T", "P", "Q", *_FLOW_TOTALS):
        return {"T": "temperature", "P": "pressure", "Q": "heat_rate"}.get(parts[1], "molar_flow")
    if len(parts) == 3 and parts[1] in _FLOW_GROUPS:
        return "molar_flow"
    return None


def numeric(value: Any) -> bool:
    return isinstance(value, float | int) and not isinstance(value, bool)


def fields(raw: Mapping[str, Any]) -> dict[str, Any]:
    """One run's M4 fields by name: `x/<id>` for the target state, `phase_branch/<path>`."""
    out: dict[str, Any] = {
        f"x/{name}": value for name, value in zip(raw["variable_ids"], raw["values"], strict=True)
    }
    out.update({f"phase_branch/{path}": value for path, value in raw["phase_branch"].items()})
    return out


def field_kind(name: str) -> str | None:
    return kind(name[2:]) if name.startswith("x/") else kind(name)


def encode(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Raw M4 fields as JSON: floats as exact hex (D7.10), the sign of a zero kept."""

    def one(value: Any) -> Any:
        return value.hex() if isinstance(value, float) else value

    return {
        "state_sha256": raw["state_sha256"],
        "variable_ids": list(raw["variable_ids"]),
        "values": [one(v) for v in raw["values"]],
        "phase_branch": {k: one(v) for k, v in raw["phase_branch"].items()},
    }


def decode(document: Mapping[str, Any]) -> dict[str, Any]:
    def one(value: Any) -> Any:
        return float.fromhex(value) if isinstance(value, str) and _is_hex(value) else value

    return {
        "state_sha256": document["state_sha256"],
        "variable_ids": list(document["variable_ids"]),
        "values": [float.fromhex(v) for v in document["values"]],
        "phase_branch": {k: one(v) for k, v in document["phase_branch"].items()},
    }


def _is_hex(text: str) -> bool:
    return text.lstrip("-").startswith("0x") or text in ("inf", "-inf", "nan")


def ulps(a: float, b: float) -> int:
    """The ulp distance of two binary64 values (D7.11); the two zeros are 0 apart."""

    def ordered(x: float) -> int:
        bits: int = struct.unpack("<q", struct.pack("<d", x))[0]
        return bits if bits >= 0 else -(bits & 0x7FFFFFFFFFFFFFFF)

    return abs(ordered(a) - ordered(b))


def zero_pattern(values: Mapping[str, Any], signed: bool) -> dict[str, str]:
    """D4.2(e): the null, NaN and exact-zero pattern; with `signed`, each zero's sign, which the
    hash cannot show (`canonical.normalize_zero`)."""
    out: dict[str, str] = {}
    for name, value in values.items():
        if value is None:
            out[name] = "null"
        elif numeric(value) and math.isnan(value):
            out[name] = "nan"
        elif numeric(value) and value == 0:
            negative = signed and isinstance(value, float) and math.copysign(1.0, value) < 0
            out[name] = "-0" if negative else "0"
    return out


def first_difference(a: Any, b: Any) -> str | None:
    if a == b:
        return None
    if isinstance(a, Mapping) and isinstance(b, Mapping):
        for key in sorted(set(a) | set(b), key=str):
            if a.get(key, "<absent>") != b.get(key, "<absent>"):
                return f"{key}: {a.get(key, '<absent>')!r} -> {b.get(key, '<absent>')!r}"
    if isinstance(a, list) and isinstance(b, list):
        for index, (x, y) in enumerate(zip(a, b, strict=False)):
            if x != y:
                return f"[{index}]: {x!r} -> {y!r}"
        return f"length {len(a)} -> {len(b)}"
    return f"{a!r} -> {b!r}"


# -- the test seam -------------------------------------------------------------------------------


def _seam() -> list[dict[str, Any]]:
    path = os.environ.get(SEAM_VARIABLE)
    if not path:
        return []
    process = "second" if os.environ.get(PROCESS_VARIABLE) == "2" else "first"
    faults: list[dict[str, Any]] = json.loads(Path(path).read_text(encoding="utf-8"))
    return [f for f in faults if f.get("process", "both") in ("both", process)]


def apply_seam(run: str, documents: Mapping[str, Any], raw: dict[str, Any]) -> Mapping[str, Any]:
    """Seeded faults on one run (tests only; `OFS_F0_SEAM`). `add` moves a target-state value by
    `delta` and re-hashes it, so the run's artifacts carry the moved state consistently; `sign`
    turns a +0.0 of the target state into -0.0 (its hash does not move); `flip_check` flips
    one check's result in the certificate."""
    from openflowsheet.canonical import state_sha256  # noqa: PLC0415

    faults = [f for f in _seam() if f.get("run") == run]
    if not faults:
        return documents
    text = json.dumps(documents, sort_keys=True)
    for fault in faults:
        if fault["kind"] in ("add", "sign"):
            index = raw["variable_ids"].index(fault["field"])
            old = raw["state_sha256"]
            value = raw["values"][index]
            raw["values"][index] = value + fault["delta"] if fault["kind"] == "add" else -0.0
            raw["state_sha256"] = state_sha256(raw["values"], raw["variable_ids"])
            text = text.replace(old, raw["state_sha256"])
    moved: dict[str, Any] = json.loads(text)
    for fault in faults:
        if fault["kind"] == "flip_check":
            check = moved["solution-certificate.json"]["checks"][fault["index"]]
            check["result"] = "fail" if check["result"] != "fail" else "pass"
    return moved


def apply_measure_seam(measured: dict[str, Any]) -> None:
    """The seam's `move_hash`: one registered hash of a measure replaced, no file edited."""
    for fault in _seam():
        if fault["kind"] == "move_hash":
            entry = measured[fault["measure"]][fault["key"]]
            if isinstance(entry, str):
                measured[fault["measure"]][fault["key"]] = hashlib.sha256(
                    entry.encode()
                ).hexdigest()
            else:
                entry[fault["field"]] = hashlib.sha256(
                    str(entry[fault["field"]]).encode()
                ).hexdigest()


# -- the change, the fingerprint, the second run --------------------------------------------------


def _git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def base_commit(override: str | None = None) -> str:
    """The base "the change" is measured from (D4.3, POL-fix-1): `override` (`--base COMMIT`),
    else the merge base of HEAD with `main` (`origin/main` in a checkout without the branch),
    the last commit where F0 passed bitwise on `main`. Never the commit that last wrote the
    registry, which leaves every later edit to `src/` "edited" for good."""
    if override:
        return _git("rev-parse", "--verify", f"{override}^{{commit}}")
    for ref in ("main", "origin/main"):
        found = subprocess.run(
            ["git", "merge-base", "HEAD", ref], cwd=ROOT, capture_output=True, text=True
        )
        if found.returncode == 0:
            return found.stdout.strip()
    raise RuntimeError("no merge base of HEAD with main or origin/main: pass --base COMMIT")


def edited_files(base: str) -> set[str]:
    """Every tracked file that differs between `base` and the working tree, and every untracked
    file not ignored."""
    changed = _git("diff", "--name-only", base).splitlines()
    untracked = _git("ls-files", "--others", "--exclude-standard").splitlines()
    return {line for line in (*changed, *untracked) if line}


def tree_state() -> tuple[str, bool]:
    """`(HEAD, dirty)`: the commit a report judges, and whether the tree differs from it."""
    return _git("rev-parse", "HEAD"), bool(_git("status", "--porcelain"))


def seam_path() -> str | None:
    """The test seam's file when one is set (`OFS_F0_SEAM`): a report made with it is no gate."""
    return os.environ.get(SEAM_VARIABLE) or None


def fingerprint() -> dict[str, Any]:
    """What this WO can record of D7.2's fingerprint; the full member is WO-POL-5's."""
    import numpy as np  # noqa: PLC0415
    from t08_rc import machine_class  # noqa: PLC0415

    return {
        "machine_class": machine_class(),
        "platform": host.platform(),
        "libc": "-".join(host.libc_ver()),
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "threads": {
            name: os.environ.get(name)
            for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
        },
    }


def second_run(selection: Sequence[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    """D4.2(a): the selected runs measured again in a fresh interpreter (`--measure-runs`), with
    the same seam; returns `(per-run measures, raw M4 fields)`."""
    with tempfile.TemporaryDirectory() as scratch:
        request, result = Path(scratch) / "runs.json", Path(scratch) / "result.json"
        request.write_text(json.dumps(sorted(selection)), encoding="utf-8")
        environment = {**os.environ, PROCESS_VARIABLE: "2", "PYTHONPATH": str(ROOT / "src")}
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "corpus_identity.py"),
                "--measure-runs",
                str(request),
                "--out",
                str(result),
            ],
            cwd=ROOT,
            env=environment,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        document = json.loads(result.read_text(encoding="utf-8"))
    return document["measures"], {k: decode(v) for k, v in document["raw"].items()}


# -- judging -------------------------------------------------------------------------------------


class Row:
    """One moved row: its findings, each `stop`, `investigate` or `ok` (D4.5's precedence)."""

    def __init__(self, measure: str, key: str, old: Any, new: Any) -> None:
        self.document: dict[str, Any] = {
            "measure": measure,
            "key": key,
            "old": old,
            "new": new,
            "explanation": {},
            "discrete": [],
            "reasons": [],
        }
        self.level = "ok"

    def flag(self, level: str, reason: str) -> None:
        order = ("ok", "investigate", "stop")
        if order.index(level) > order.index(self.level):
            self.level = level
        self.document["reasons"].append(f"{level.upper()}: {reason}")

    def discrete(self, name: str, old: Any, new: Any) -> None:
        difference = first_difference(old, new)
        self.document["discrete"].append(
            {"name": name, "equal": difference is None, "first_difference": difference}
        )
        if difference is not None:
            self.flag("investigate", f"discrete result {name} differs ({difference})")

    def finish(self) -> dict[str, Any]:
        self.document["verdict"] = {"ok": "RE-PIN", "investigate": "INVESTIGATE", "stop": "STOP"}[
            self.level
        ]
        return self.document


def _ratio(x: float, y: float, tau: float, scale: float) -> float:
    """|x − y| / (τ · max(|x|, |y|, s_f)) (ADR 0079 D4.3's form); 0 when equal."""
    if x == y:
        return 0.0
    return abs(x - y) / (tau * max(abs(x), abs(y), scale))


def judge_m4(
    row: Row,
    new: Mapping[str, Any],
    anchors: Mapping[str, Any] | None,
) -> None:
    """D4.2(b) to (e) for one moved run, against A0 and the run's anchor. D4.2(e)'s zero pattern
    carries the sign of each zero of the target state (raw, before canonicalization)."""
    if anchors is None or row.document["key"] not in anchors["runs"]:
        row.flag("investigate", "no A0 for this run (benchmarks/f0/anchors.json)")
        return
    entry = anchors["runs"][row.document["key"]]
    a0 = fields(decode(entry["a0"]))
    now = fields(new)
    row.discrete(
        "variable_ids",
        sorted(k for k in a0 if k.startswith("x/")),
        sorted(k for k in now if k.startswith("x/")),
    )
    row.discrete(
        "phase_branch labels",
        {k: v for k, v in a0.items() if k.startswith("phase_branch/") and not numeric(v)},
        {k: v for k, v in now.items() if k.startswith("phase_branch/") and not numeric(v)},
    )
    row.discrete(
        "phase_branch leaves",
        sorted(k for k in a0 if k.startswith("phase_branch/")),
        sorted(k for k in now if k.startswith("phase_branch/")),
    )
    row.discrete("null, NaN and zero pattern", zero_pattern(a0, True), zero_pattern(now, True))
    signs = sign_only_changes(a0, now)
    if signs:
        # ADR 0080 Amendment 1 item 1: a sign-only change is a STOP, inside a moved row too.
        row.flag("stop", f"the sign of a zero changed at {', '.join(signs)} (Amendment 1 item 1)")
    anchor = entry["anchor"]
    families: dict[str, dict[str, Any]] = {}
    unclassified: list[str] = []
    compared = 0
    for name in sorted(set(a0) & set(now)):
        x, a = now[name], a0[name]
        if not (numeric(x) and numeric(a)):
            continue
        x, a = float(x), float(a)
        if not (math.isfinite(x) and math.isfinite(a)):
            continue  # the NaN pattern is discrete (D4.2(e)); an infinity has no ratio
        compared += 1
        field_kind_ = field_kind(name)
        if field_kind_ is None:
            unclassified.append(name)
        family = families.setdefault(
            field_kind_ or "relative-only", {"anchor": None, "drift": None}
        )
        drift = _ratio(x, a, TAU_DRIFT, SCALES.get(field_kind_ or "", 0.0))
        if family["drift"] is None or drift > family["drift"]["ratio"]:
            family["drift"] = {"ratio": drift, "field": name}
        column = name[2:] if name.startswith("x/") else None
        if anchor is not None and column in anchor["fields"]:
            registered = anchor["fields"][column]
            ratio = (
                float(abs(Decimal(repr(x)) - Decimal(registered["value"]))) / registered["tau_A"]
            )
            if family["anchor"] is None or ratio > family["anchor"]["ratio"]:
                family["anchor"] = {"ratio": ratio, "field": name}
    moved = moved_floats(a0, now)
    row.document.update(
        {
            "families": families,
            "n_fields": compared,
            "no_anchor": anchor is None,
            "label": "regression only, not validation" if anchor is None else "anchored",
            "moved_floats": moved,
            "relative_only_fields": unclassified,
        }
    )
    for family_name, family in families.items():
        for check in ("anchor", "drift"):
            found = family[check]
            if found is not None and found["ratio"] > 1.0:
                row.flag(
                    "investigate",
                    f"{check} ratio {found['ratio']:.6g} > 1 at {found['field']} ({family_name})",
                )


def moved_floats(a0: Mapping[str, Any], now: Mapping[str, Any]) -> list[dict[str, Any]]:
    """D7.11: every finite numeric field whose bits differ from A0's, with its ulp distance (the
    report's `moved_floats`; `--record` re-measures them bitwise)."""
    moved: list[dict[str, Any]] = []
    for name in sorted(set(a0) & set(now)):
        x, a = now[name], a0[name]
        if not (numeric(x) and numeric(a)):
            continue
        x, a = float(x), float(a)
        if math.isfinite(x) and math.isfinite(a) and x.hex() != a.hex():
            moved.append({"field": name, "a0": a.hex(), "new": x.hex(), "ulps": ulps(x, a)})
    return moved


def _parse_model_version(text: str) -> dict[str, str] | None:
    """D4.3's terms of a v1 `model_version`: `<configuration>-<impl12>-<data12>@<structure>`."""
    if "@" not in text:
        return None
    left, structure = text.rsplit("@", 1)
    parts = left.rsplit("-", 2)
    if len(parts) != 3:
        return None
    return {
        "configuration": parts[0],
        "implementation": parts[1],
        "data_lock": parts[2],
        "structure": structure,
    }


def judge_m2(row: Row, edited: set[str], m6: M6Identity | None) -> None:
    """D4.3 on one run's moved M2 row. The implementation term is explained only through the
    run's own provider (`implementation`); a moved structure digest is a discrete result
    (D4.2(e): ids and row accumulation), never explained into a RE-PIN by an edited file."""
    old, new = row.document["old"], row.document["new"]
    if old.get("constants_sha256") != new.get("constants_sha256"):
        row.flag("investigate", "constants_sha256 moved: a data change, outside D4.3 (D4.6)")
    if old.get("model_version") == new.get("model_version"):
        return
    before = _parse_model_version(str(old.get("model_version")))
    after = _parse_model_version(str(new.get("model_version")))
    if before is None or after is None:
        row.flag("stop", "model_version not decomposable into D4.3's terms: unexplained")
        return
    terms = sorted(term for term in before if before[term] != after[term])
    explanation = row.document["explanation"]
    explanation["moved_terms"] = terms
    source = sorted(path for path in edited if path.startswith("src/openflowsheet/"))
    for term in terms:
        if term == "implementation":
            reason = implementation(explanation, before[term], after[term], edited, m6)
            if reason is not None:
                row.flag("stop", reason)
        elif term in ("configuration", "data_lock"):
            row.flag("investigate", f"{term} term moved: an input or data change (D4.3, D4.6)")
        elif term == "structure":
            if not source:
                row.flag("stop", "structure term moved and the change edits no file under src/")
            row.discrete("structure document (ids, row accumulation)", before[term], after[term])


def implementation(
    explanation: dict[str, Any], before: str, after: str, edited: set[str], m6: M6Identity | None
) -> str | None:
    """D4.3 for a run's moved implementation term (`implementation_sha256[:12]` of its provider):
    explained when the registered members name the provider by its old prefix, the new prefix is
    that provider's `implementation_sha256` on this tree, and the change edits a file that feeds
    it (M9's scan, `corpus_identity.provider_sources`). `None` when explained, else the reason."""
    if m6 is None:
        return "implementation term moved and no registered identity members name its provider"
    entries = sorted(
        name
        for name, members in m6.registered.items()
        if str(members.get("implementation_sha256", ""))[:12] == before
    )
    if not entries:
        return f"implementation term moved and no registered provider has the prefix {before}"
    providers = sorted({str(m6.registered[name].get("provider_id")) for name in entries})
    now = {str(m6.measured.get(name, {}).get("implementation_sha256", ""))[:12] for name in entries}
    feeding = sorted({path for name in entries for path in m6.sources.get(name, ())} & edited)
    explanation["implementation"] = {"providers": providers, "edited_sources": feeding}
    explanation["implementation_explained"] = False
    if now != {after}:
        return (
            f"implementation term moved to {after}, not the implementation_sha256 of its "
            f"provider {', '.join(providers)} on this tree"
        )
    if not feeding:
        return f"implementation term moved and the change edits no file that feeds {providers}"
    explanation["implementation_explained"] = True
    return None


@dataclass(frozen=True)
class M6Identity:
    """D4.4's inputs: per sample entry (the name without `sample/`) the registered `_identity`
    members (`benchmarks/f0/m6-identity.json`), the members on this tree, the files feeding its
    provider's `implementation_sha256`, and `rekey`, the cache's key of each named entry with
    the given members in place of its own (`corpus_identity.m6_sample`)."""

    registered: Mapping[str, Mapping[str, Any]]
    measured: Mapping[str, Mapping[str, Any]]
    sources: Mapping[str, Sequence[str]]
    rekey: Callable[[Mapping[str, Mapping[str, Any]]], Mapping[str, str]]


def judge_m6_sample(rows: Sequence[Row], m6: M6Identity | None, edited: set[str]) -> None:
    """D4.4 on the moved sample keys: each moved member must be one a substitution may put back,
    explained by an edited file that feeds it; then the key recomputed with the registered
    members in place of the moved ones must equal the registered key bitwise."""
    substituted: dict[str, dict[str, Any]] = {}
    for row in rows:
        name = row.document["key"].removeprefix("sample/")
        if m6 is None or name not in m6.registered or name not in m6.measured:
            row.flag("stop", "M6 sample key moved and no registered identity members (D4.4)")
            continue
        old, new = m6.registered[name], m6.measured[name]
        moved = sorted(m for m in {*old, *new} if old.get(m) != new.get(m))
        explanation = row.document["explanation"]
        explanation["moved_members"] = moved
        if not moved:
            row.flag(
                "stop",
                "M6 sample key moved with every identity member equal: its input part or the "
                "key code moved (D4.4)",
            )
            continue
        for member in moved:
            if member in M6_SUBSTITUTED:
                feeding = sorted(set(m6.sources.get(name, ())) & edited)
                explanation["edited_sources"] = feeding
                if not feeding:
                    row.flag(
                        "stop",
                        f"{member} moved and the change edits no file that feeds it "
                        f"({', '.join(m6.sources.get(name, ())) or 'none found'})",
                    )
            elif member in M6_DATA:
                row.flag("investigate", f"{member} moved: a data change, outside D4.3 (D4.6)")
            else:
                row.flag(
                    "stop",
                    f"{member} moved: D4.4 never substitutes it",
                )
        if row.level != "stop":
            substituted[name] = {**new, **{m: old.get(m) for m in moved}}
    if not substituted:
        return
    assert m6 is not None
    keys = m6.rekey(substituted)
    for row in rows:
        name = row.document["key"].removeprefix("sample/")
        if name not in substituted:
            continue
        key = keys[row.document["key"]]
        row.document["explanation"]["substituted_key"] = key
        if key != row.document["old"]:
            row.flag(
                "stop", "the key with the registered members put back is not the registered key"
            )


def _pointer_token(name: str) -> str:
    """RFC 6901's escape of one key in a JSON pointer."""
    return name.replace("~", "~0").replace("/", "~1")


def substitute_strings(
    node: Any,
    replacements: Mapping[str, str],
    pointer: str = "",
    label: tuple[str, str] | None = None,
    *,
    plan_id: bool = False,
) -> tuple[Any, list[str]]:
    """`node` with every string *value* equal as a whole to a key of `replacements` replaced by
    its value, at any depth; keys are untouched and a substring is never replaced (F6GAP rulings
    A1 §9.2 item 3 (iii)). One exception (rulings A2 §10.2 item 2): with `label` = (measured,
    registered) model_version labels, a value held under a key named exactly `plan_id` that
    starts with `measured + "-"` gets `registered + "-"` in that place. Returns the new node and
    the JSON pointers of the replaced values, in document order (one pass)."""
    if isinstance(node, str):
        if node in replacements:
            return replacements[node], [pointer]
        if plan_id and label is not None and node.startswith(f"{label[0]}-"):
            return f"{label[1]}-{node[len(label[0]) + 1 :]}", [pointer]
        return node, []
    found: list[str] = []
    if isinstance(node, Mapping):
        out: dict[str, Any] = {}
        for name, value in node.items():
            out[name], at = substitute_strings(
                value,
                replacements,
                f"{pointer}/{_pointer_token(str(name))}",
                label,
                plan_id=name == "plan_id",
            )
            found += at
        return out, found
    if isinstance(node, list):
        items: list[Any] = []
        for index, value in enumerate(node):
            item, at = substitute_strings(value, replacements, f"{pointer}/{index}", label)
            items.append(item)
            found += at
        return items, found
    return node, []


def plan_labels(registered: str | None, measured: str | None) -> tuple[str, str] | None:
    """(measured, registered) `split_model_version` labels for rulings A2's plan-id clause, or
    None when the model_version did not move, either value does not parse, or the labels are
    equal (§10.2 item 2)."""
    from openflowsheet.canonical import split_model_version  # noqa: PLC0415

    if registered is None or measured is None or registered == measured:
        return None
    try:
        new, old = split_model_version(measured)[0], split_model_version(registered)[0]
    except (TypeError, ValueError):
        return None
    return (new, old) if new != old else None


def judge_m3(row: Row, m2: Row | None, raw: Mapping[str, Any]) -> None:
    """One moved M3 row judged through what it covers (F6GAP rulings A1 §9.2, A2 §10; ADR 0080
    D4.1 with D4.4's method). Explained iff (i) the run's measured R0 projection (`raw`'s
    `r0_projection`, kept by `corpus_identity.runs`) hashes to the row's `new`; (ii) the run's M2
    row moved and carries no `stop` or `investigate` finding; and (iv) with (iii) every string
    value equal as a whole to the run's measured `model_version` (and `constants_sha256`, if it
    moved) replaced by the registered one, and the measured model_version label at the start of
    a `plan_id` value replaced by the registered label (A2 §10.2 item 2, `substitute_strings`),
    the projection hashes bitwise to the registered `artifact_r0_sha256`. Otherwise D2.7's STOP
    stands."""
    from openflowsheet.run.identity import r0_sha256  # noqa: PLC0415

    kept = f"kept exact: {KEPT_EXACT['M3']}"
    projection = raw.get("r0_projection")
    if projection is None or r0_sha256(projection) != row.document["new"]["artifact_r0_sha256"]:
        row.flag("stop", f"{kept}; R0 projection does not reproduce the measured hash")
        return
    if m2 is None:
        row.flag("stop", f"{kept}; the run's M2 row did not move")
        return
    if m2.level != "ok":
        row.flag("stop", f"{kept}; the run's M2 row is not explained ({m2.level})")
        return
    old, new = m2.document["old"], m2.document["new"]
    replacements = {
        new[name]: old[name]
        for name in ("model_version", "constants_sha256")
        if old.get(name) != new.get(name)
    }
    label = plan_labels(old.get("model_version"), new.get("model_version"))
    substituted, pointers = substitute_strings(projection, replacements, label=label)
    found = r0_sha256(substituted)
    row.document["explanation"].update({"substituted": pointers, "substituted_r0_sha256": found})
    if found != row.document["old"]["artifact_r0_sha256"]:
        row.flag(
            "stop",
            f"{kept}; with its run's registered identity strings put back the projection does "
            "not hash to the registered value",
        )


def judge_trails(trails: Sequence[Row], rows: Sequence[Row]) -> None:
    """POL-1-4 on the runs' M6 key trails: a count change is a discrete result; a digest move is
    explained by that run's own moved M4 state, or by that run's own M2 row with an explained
    implementation term (a moved data lock or configuration gives INVESTIGATE); else a STOP."""
    by_run = {(r.document["measure"], r.document["key"]): r for r in rows}
    for row in trails:
        key, old, new = row.document["key"], row.document["old"], row.document["new"]
        if old["n_keys"] != new["n_keys"]:
            row.discrete("n_keys", old["n_keys"], new["n_keys"])
            continue
        if ("M4", key) in by_run:
            row.document["explanation"]["trail"] = "its run's M4 state moved"
            continue
        m2 = by_run.get(("M2", key))
        explanation = m2.document["explanation"] if m2 is not None else {}
        if explanation.get("implementation_explained"):
            row.document["explanation"]["trail"] = "its run's implementation term moved, explained"
        elif {"configuration", "data_lock"} & set(explanation.get("moved_terms", ())):
            row.flag("investigate", "key trail moved with its run's input or data term (D4.6)")
        else:
            row.flag(
                "stop",
                "key trail moved with neither its run's state nor its run's own explained "
                "implementation term moved",
            )


def judge(
    registered: Mapping[str, Any],
    measured: Mapping[str, Any],
    raw: Mapping[str, Any],
    *,
    anchors: Mapping[str, Any] | None,
    edited: set[str],
    rerun: Any = second_run,
    subset: bool = False,
    m6: M6Identity | None = None,
) -> tuple[str, list[dict[str, Any]], dict[str, dict[str, int]]]:
    """D4.5's verdict, the moved rows and per-measure counts. `measured` may be a subset of the
    measures, and with `subset` (tests) the measured rows alone are judged; a missing or extra
    row is a STOP."""
    rows: list[Row] = []
    trails: list[Row] = []
    r0_rows: list[Row] = []
    counts: dict[str, dict[str, int]] = {}
    for measure, actual in measured.items():
        expected = registered["measures"][measure]
        keys = sorted(set(actual) if subset else set(expected) | set(actual))
        moved = [k for k in keys if expected.get(k) != actual.get(k)]
        counts[measure] = {
            "compared": len(keys),
            "equal": len(keys) - len(moved),
            "moved": len(moved),
        }
        rows.extend(Row(measure, k, expected.get(k), actual.get(k)) for k in moved)
    moved_runs = {
        row.document["key"]
        for row in rows
        if row.document["measure"] in ("M2", "M3", "M4", "M5", "M6")
        and not row.document["key"].startswith("sample/")
    }
    second: tuple[dict[str, Any], dict[str, Any]] | None = (
        rerun(sorted(moved_runs)) if moved_runs else None
    )
    for row in rows:
        measure, key = row.document["measure"], row.document["key"]
        if row.document["old"] is None or row.document["new"] is None:
            row.flag(
                "stop",
                "registered, not measured"
                if row.document["new"] is None
                else "measured, not registered",
            )
            continue
        if measure == "M3":
            r0_rows.append(row)
        elif measure in KEPT_EXACT:
            row.flag("stop", f"kept exact: {KEPT_EXACT[measure]}")
        if second is not None and key in moved_runs:
            again = second[0].get(key, {}).get(measure)
            same_raw = encode(second[1][key]) == encode(raw[key]) if key in raw else True
            row.document["reproduced"] = again == row.document["new"] and same_raw
            if not row.document["reproduced"]:
                row.flag(
                    "stop", "not reproduced by a second run in a fresh process (D4.2(a), D2.1)"
                )
        if measure == "M9":
            row.document["explanation"]["edited"] = key in edited
            if key not in edited:
                row.flag("stop", f"{key}: hash moved and the change does not edit the file")
        elif measure == "M2":
            judge_m2(row, edited, m6)
        elif measure == "M6" and not key.startswith("sample/"):
            trails.append(row)
        elif measure == "M4":
            row.discrete(
                "n_state_hashes",
                row.document["old"]["n_state_hashes"],
                row.document["new"]["n_state_hashes"],
            )
            per_artifact = registered.get("state_hash_counts", {}).get(key)
            if per_artifact is None:
                row.document["explanation"]["state_hash_counts"] = (
                    "not registered (the registry predates them): the total is compared"
                )
            else:
                row.discrete(
                    "state hashes per artifact",
                    per_artifact,
                    raw.get(key, {}).get("state_hash_counts"),
                )
            judge_m4(row, raw[key], anchors)
    judge_trails(trails, rows)
    m2_rows = {r.document["key"]: r for r in rows if r.document["measure"] == "M2"}
    for row in r0_rows:
        judge_m3(row, m2_rows.get(row.document["key"]), raw.get(row.document["key"], {}))
    judge_m6_sample(
        [
            r
            for r in rows
            if r.document["measure"] == "M6"
            and r.document["key"].startswith("sample/")
            and r.document["old"] is not None
            and r.document["new"] is not None
        ],
        m6,
        edited,
    )
    documents = [row.finish() for row in rows]
    judged = {d["key"] for d in documents if d["measure"] == "M4"}
    documents.extend(sign_rows(raw, anchors, judged))
    levels = {d["verdict"] for d in documents}
    verdict = (
        "STOP"
        if "STOP" in levels
        else "INVESTIGATE"
        if "INVESTIGATE" in levels
        else "RE-PIN"
        if documents
        else "PASS"
    )
    return verdict, documents, counts


def sign_only_changes(a0: Mapping[str, Any], now: Mapping[str, Any]) -> list[str]:
    """ADR 0080 Amendment 1 item 1: the fields that are an exact zero in both and whose sign of
    zero differs (the hash maps -0.0 and +0.0 to one digest)."""
    before, after = zero_pattern(a0, signed=True), zero_pattern(now, signed=True)
    return sorted(
        name for name in set(before) & set(after) if {before[name], after[name]} == {"0", "-0"}
    )


def sign_rows(
    raw: Mapping[str, Any], anchors: Mapping[str, Any] | None, judged: set[str]
) -> list[dict[str, Any]]:
    """ADR 0080 Amendment 1 item 1: the raw zero and sign masks of every covered final state
    against A0's, also where the hashes agree (a run judged as a moved M4 row has them among its
    discrete results). A sign-only change is a STOP."""
    out: list[dict[str, Any]] = []
    for run, new in sorted(raw.items()):
        if anchors is None or run in judged or run not in anchors["runs"]:
            continue
        a0 = decode(anchors["runs"][run]["a0"])
        difference = first_difference(
            zero_pattern(fields(a0), signed=True), zero_pattern(fields(new), signed=True)
        )
        if difference is not None:
            out.append(
                {
                    "measure": "M4",
                    "key": run,
                    "old": a0["state_sha256"],
                    "new": new["state_sha256"],
                    "explanation": {},
                    "discrete": [
                        {
                            "name": "signed zero pattern",
                            "equal": False,
                            "first_difference": difference,
                        }
                    ],
                    "reasons": ["STOP: the sign of a zero changed (ADR 0080 Amendment 1 item 1)"],
                    "verdict": "STOP",
                }
            )
    return out


def summary_line(verdict: str, counts: Mapping[str, Mapping[str, int]]) -> str:
    moved = sum(c["moved"] for c in counts.values())
    parts = ", ".join(f"{m} {c['moved']}/{c['compared']}" for m, c in counts.items())
    return f"F0 DIFF {verdict}: {moved} moved ({parts})"


def report(
    verdict: str,
    rows: list[dict[str, Any]],
    counts: Mapping[str, Mapping[str, int]],
    *,
    registry: Path,
    reason: str | None,
    edited: set[str],
    base: str,
    anchors_path: Path = ANCHORS,
) -> dict[str, Any]:
    """D4.5's `f0-diff.json`."""
    anchors_sha = (
        hashlib.sha256(anchors_path.read_bytes()).hexdigest() if anchors_path.exists() else None
    )
    anchor_files: dict[str, str] = {}
    if anchors_path.exists():
        for path in json.loads(anchors_path.read_text(encoding="utf-8"))["anchor_files"]:
            anchor_files[path] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    commit, dirty = tree_state()
    return {
        "format": FORMAT,
        "verdict": verdict,
        "summary": summary_line(verdict, counts),
        "registry_sha256": hashlib.sha256(registry.read_bytes()).hexdigest(),
        "base_commit": base,
        "commit": commit,
        "dirty": dirty,
        "seam": seam_path(),
        "fingerprint": fingerprint(),
        "reason": reason,
        "anchors_sha256": anchors_sha,
        "anchor_files": anchor_files,
        "edited_files": sorted(edited),
        "measures": dict(counts),
        "rows": rows,
    }


def validate(document: Mapping[str, Any]) -> None:
    import jsonschema  # noqa: PLC0415

    jsonschema.validate(document, json.loads(SCHEMA.read_text(encoding="utf-8")))
