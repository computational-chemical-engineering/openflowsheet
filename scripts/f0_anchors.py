"""F0's anchors and A0 (ADR 0080 D4.2(c), (f); D11 row WO-POL-2): `benchmarks/f0/anchors.json`.

Per registered run: its independent anchor (file, key, and per anchored field the registered value
and τ_A with its citation), or NO ANCHOR with the reason; and A0, the run's M4 fields as raw
binary64 (exact hex, D7.10) at a recorded `main` commit where `corpus_identity.py --check` passes.

A run is anchored where `benchmarks/registry.yaml` registers its case as `verified_at_reference`
against a reference file, and the T06 comparator (`tests/test_t06_w5_corpus.expected_root`) maps
that reference to state columns; τ_A is the allowance T02 §6.4 registers for the column's kind.
SYN-001's other registered variants are mapped by the K02 comparator
(`tests/test_k02_flowsheet.reference_state`, τ_A as T02 §6.4), and S11's TH-R1 by its own
comparator (`tests/test_s11_thermal_solve.th_r1_expected`, τ_A its bounds, on the columns S11.A61
registers). Every other run is listed in `NO_ANCHOR` with its reason, and is judged against
A0 alone.

    PYTHONPATH=src .venv/bin/python scripts/f0_anchors.py --emit [--at COMMIT]  # solves the corpus
    PYTHONPATH=src .venv/bin/python scripts/f0_anchors.py --check   # no solve
    PYTHONPATH=src .venv/bin/python scripts/f0_anchors.py --emit-identity   # D4.4, no solve
    PYTHONPATH=src .venv/bin/python scripts/f0_anchors.py --refresh   # anchor sources, no solve

`--emit-identity` writes `benchmarks/f0/m6-identity.json`, the `_identity` members of every
committed M6 sample entry (D4.4), refused unless each entry re-keyed from them gives its
registered key bitwise; `--check` verifies the same, and `corpus_identity.py --record` refreshes
the file with the registry.

`--emit` refuses when a recomputed `state_sha256` of A0 differs from the registered M4 hash, an
anchored field lacks a citation, a run is unclassified, or an anchored field fails its own anchor
at A0. `--check` rebuilds the file from the anchor sources and the committed A0 values (A0 never
moves, D4.2(f)) under the same refusals, and compares bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
for _entry in (ROOT / "scripts", ROOT / "tests", ROOT):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

ANCHORS: Final = ROOT / "benchmarks" / "f0" / "anchors.json"
REGISTRY: Final = ROOT / "benchmarks" / "f0" / "corpus.json"
CASES: Final = ROOT / "benchmarks" / "registry.yaml"
FORMAT: Final = "f0-anchors-v1"
THREAD_VARIABLES: Final = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
#: τ_A's citation for every anchored column.
CITATION: Final = (
    "docs/derivations/T02-recycle-spec.md §6.4 (registered agreement 3.1e-7 mol/s, 1e-5 K, "
    "0.1 Pa, 1e-2 W by kind; tests/t06_support.py ALLOWANCE), case reference by "
    "benchmarks/registry.yaml corpus expected.reference_key, columns by "
    "tests/test_t06_w5_corpus.py expected_root"
)
#: SYN-001's other registered variants (POL-1b): P01's values laid over the state by the tested
#: K02 comparator, stream columns only as `test_t06_w5_corpus._nominal_root` takes them.
SYN001_REFERENCE: Final = "benchmarks/syn001/reference_values.yaml"
SYN001_VARIANTS: Final = (
    "SYN-001-once-through",
    "SYN-001-high-recycle",
    "SYN-001-all-liquid-310K",
    "SYN-001-all-vapor-420K",
)
SYN001_CITATION: Final = (
    "docs/derivations/T02-recycle-spec.md §6.4 (registered agreement with P01's 20-digit values "
    "3.1e-7 mol/s, 1e-5 K, 0.1 Pa, 1e-2 W by kind; tests/test_t06_w5_corpus.py _allowance), "
    "columns by tests/test_k02_flowsheet.py reference_state (all five variants), stream columns "
    "only as tests/test_t06_w5_corpus.py _nominal_root"
)
#: S11's thermal flowsheets with a registered reference (POL-1b): `run -> (comparator, citation)`.
S11_REFERENCE: Final = "benchmarks/s11/thermal_reference.yaml"
S11_ANCHORED: Final[dict[str, tuple[str, str]]] = {
    "TH-R1": (
        "th_r1_expected",
        "docs/derivations/S11-units-design.md S11.A61 (flows within 1e-6 relative, T within "
        "1e-5 K of the reference script's sequential-modular solution), columns and bounds by "
        "tests/test_s11_thermal_solve.py th_r1_expected, less the columns A61 does not register",
    ),
}
#: Columns a comparator bounds that its registration does not (POL review ruling on S11.A59):
#: S11.A61 registers flows and T only, so TH-R1's pump work is the test's own bound.
S11_UNREGISTERED: Final[dict[str, tuple[str, ...]]] = {"TH-R1": ("P.W",)}
_SPEC_GAP: Final = (
    "the registering file holds the case, but no tested comparator maps it to state columns "
    "with a registered tolerance; carrying one in is a follow-up (docs/POL_DECISIONS.md)"
)
NO_STATE: Final = "no certificate, so no final state: the run's M4 row holds no float"
#: Every run without an anchor, with the reason (D4.2(c)); a run in neither list is unclassified.
NO_ANCHOR: Final[dict[str, str]] = {
    **{
        f"s11-gp/{name}": "ADR 0080 D4.2(c): S11.A69 to A71 check self-consistency, not values "
        "(OQ-2; no registered independent reference found in docs/derivations/S11-*.md)"
        for name in ("GP-C1", "GP-C2", "GP-C3", "GP-M1", "GP-M2")
    },
    "m02/C1-FLASH-F1-M02-v1": "ADR 0080 D4.2(c), OQ-2: no registered independent reference "
    "found for the C1 flash",
    "s11-th/TH-C1": "S11.A59 registers one tolerance, 1e-7 relative on the cycle efficiency "
    "(-W_t - W_p)/Q_b, a derived quantity; the per-column bounds on P.W, B.Q and T.W are the "
    "test's own (tests/test_s11_thermal_solve.py th_c1_expected), neither implied by A59 nor "
    "implying it (POL review ruling on S11.A59, docs/reviews/POL-review.md)",
    "s11-th/TH-V1": "benchmarks/s11/thermal_reference.yaml holds no TH-V1 entry, and its tested "
    "comparator (tests/test_s11_thermal_solve.py test_th_v1_valve_to_drum_converges_and_verifies) "
    "compares the state with the units' own sequential evaluation: self-consistency, not an "
    "independent reference",
    **{
        f"g8/SYN-001-A02-{name}": "registered in benchmarks/registry.yaml against "
        "benchmarks/t02, t03 or t04 reference_values.yaml: " + _SPEC_GAP
        for name in (
            "340-two-phase-guess",
            "355-dew-guess-377",
            "355-dew-guess",
            "355-liquid-guess",
            "355",
            "360-liquid-guess",
            "360-vapor-guess",
            "360",
            "365",
        )
    },
    **{
        f"g8/SYN-001-T06-{name}": "a T06 restatement or positive control with no "
        "verified_at_reference registration of its own in benchmarks/registry.yaml"
        for name in (
            "PC2",
            "REF01",
            "REF02",
            "REF03",
            "REF04",
            "REF05",
            "REF06",
            "REF07",
            "STA03-degC",
            "STA03-kgs",
        )
    },
}


def registrations() -> dict[str, dict[str, str]]:
    """The fixture name -> `{reference, reference_key}` of every `verified_at_reference` case of
    the registry's corpus, and of every registered case that names a reference of its own."""
    import yaml  # noqa: PLC0415

    document = yaml.safe_load(CASES.read_text(encoding="utf-8"))
    found: dict[str, dict[str, str]] = {}
    for case in document["cases"]:
        if case.get("reference_key"):
            found[case["case_id"]] = {
                "reference": case["reference"],
                "reference_key": case["reference_key"],
            }
    for case in document["corpus"]["cases"]:
        expected = case.get("expected") or {}
        if expected.get("outcome") == "verified_at_reference":
            found[case["fixture"]] = {
                "reference": expected["reference"],
                "reference_key": expected["reference_key"],
            }
    return found


def anchor_of(run: str, registered: Mapping[str, Mapping[str, str]]) -> dict[str, Any] | None:
    """The run's anchor, or `None` where the comparator does not map its registration."""
    from test_t06_w5_corpus import expected_root  # noqa: PLC0415

    name = run.split("/", 1)[1]
    if run in NO_ANCHOR:
        return None
    if name in SYN001_VARIANTS:
        return _syn001_anchor(name)
    if run.startswith("s11-th/") and name in S11_ANCHORED:
        return _s11_anchor(name)
    if name not in registered:
        return None
    registration = registered[name]
    root = expected_root(registration)
    return {
        "file": registration["reference"],
        "key": registration["reference_key"],
        "citation": CITATION,
        "fields": {
            column: {"value": str(value), "tau_A": allowance}
            for column, (value, allowance) in sorted(root.items())
        },
    }


def _syn001_anchor(name: str) -> dict[str, Any]:
    """A registered SYN-001 variant: `test_k02_flowsheet.reference_state` over the K02 flowsheet,
    its stream columns, τ_A by kind (`test_t06_w5_corpus._allowance`)."""
    from conftest import load_yaml  # noqa: PLC0415
    from test_k02_flowsheet import flowsheet_for, reference_state, variants  # noqa: PLC0415
    from test_t06_w5_corpus import _allowance  # noqa: PLC0415

    case = variants(load_yaml(ROOT / SYN001_REFERENCE))[name]
    state = reference_state(case, flowsheet_for(case).spec())
    return {
        "file": SYN001_REFERENCE,
        "key": f"variants[case_id={name}]",
        "citation": SYN001_CITATION,
        "fields": {
            column: {"value": repr(value), "tau_A": _allowance(column)}
            for column, value in sorted(state.items())
            if column.startswith("S")
        },
    }


def _s11_anchor(name: str) -> dict[str, Any]:
    """A registered S11 thermal flowsheet: its tested comparator's columns, τ_A its bound."""
    import test_s11_thermal_solve  # noqa: PLC0415

    comparator, citation = S11_ANCHORED[name]
    expected = getattr(test_s11_thermal_solve, comparator)(test_s11_thermal_solve.FLOWSHEETS[name])
    return {
        "file": S11_REFERENCE,
        "key": f"flowsheets.{name}",
        "citation": citation,
        "fields": {
            column: {"value": repr(value), "tau_A": bound}
            for column, (value, bound) in sorted(expected.items())
            if column not in S11_UNREGISTERED.get(name, ())
        },
    }


def build(
    a0: Mapping[str, Mapping[str, Any]],
    registered_m4: Mapping[str, Mapping[str, Any]],
    runs: Sequence[str],
    commit: str,
    *,
    anchors: Mapping[str, dict[str, Any] | None] | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    """`(document, refusals)`: the anchors document from A0 (encoded, `f0_diff.encode`), or the
    reasons it is refused (D11 row 2). `anchors` replaces the derived anchors (tests)."""
    import f0_diff  # noqa: PLC0415

    from openflowsheet.canonical import state_sha256  # noqa: PLC0415

    refusals: list[str] = []
    registered = registrations() if anchors is None else {}
    entries: dict[str, Any] = {}
    for run in runs:
        state = f0_diff.decode(a0[run])
        if state["state_sha256"] is None:
            # A run that ends without a certificate has no final state, so no M4 float.
            if registered_m4[run]["target_state_sha256"] is not None or state["values"]:
                refusals.append(f"{run}: A0 holds no state, the registered M4 hash does")
            entries[run] = {"a0": dict(a0[run]), "anchor": None, "no_anchor": NO_STATE}
            continue
        anchor = anchors.get(run) if anchors is not None else anchor_of(run, registered)
        if anchor is None and run not in NO_ANCHOR:
            refusals.append(f"{run}: unclassified (neither anchored nor NO ANCHOR)")
            continue
        recomputed = state_sha256(state["values"], state["variable_ids"])
        if recomputed != registered_m4[run]["target_state_sha256"]:
            refusals.append(f"{run}: A0's state_sha256 {recomputed} is not the registered M4 hash")
        if anchor is not None:
            values = dict(zip(state["variable_ids"], state["values"], strict=True))
            for column, field in anchor["fields"].items():
                if not anchor.get("citation"):
                    refusals.append(f"{run}: {column} has no citation for its tau_A")
                if column not in values:
                    refusals.append(f"{run}: anchored column {column} is not in the state")
                    continue
                error = abs(Decimal(repr(values[column])) - Decimal(field["value"]))
                if error > Decimal(repr(field["tau_A"])):
                    refusals.append(f"{run}: {column} fails its anchor at A0 ({error} > tau_A)")
        entry: dict[str, Any] = {"a0": dict(a0[run]), "anchor": anchor}
        if anchor is None:
            entry["no_anchor"] = NO_ANCHOR[run]
        entries[run] = entry
    if refusals:
        return None, refusals
    files = sorted({e["anchor"]["file"] for e in entries.values() if e["anchor"] is not None})
    return {
        "format": FORMAT,
        "a0_commit": commit,
        "provenance": "scripts/f0_anchors.py --emit at a0_commit, where corpus_identity.py "
        "--check passed; A0 never moves with a re-pin (ADR 0080 D4.2(f))",
        "anchor_files": {path: _sha256((ROOT / path).read_bytes()) for path in files},
        "no_anchor": sorted(run for run, e in entries.items() if e["anchor"] is None),
        "runs": entries,
    }, []


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def text(document: Mapping[str, Any]) -> str:
    return json.dumps(document, indent=1, sort_keys=True) + "\n"


def _finish(document: dict[str, Any] | None, refusals: Sequence[str]) -> int:
    if document is None:
        print(f"FAIL f0_anchors refused: {len(refusals)} reasons")
        for reason in refusals:
            print(f"  {reason}")
        return 1
    print(f"NO ANCHOR ({len(document['no_anchor'])}): {', '.join(document['no_anchor'])}")
    return 0


def _git(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, text=True)


def emit(at: str = "HEAD") -> int:
    """Solve the corpus and write the file, A0 standing for commit `at`: the working tree must
    hold `at`'s bytes for everything a run reads (`src/`, `tests/`, `benchmarks/` but `f0/`)."""
    import corpus_identity  # noqa: PLC0415
    import f0_diff  # noqa: PLC0415

    commit = _git("rev-parse", at).stdout.strip()
    paths = ("src", "tests", "benchmarks", ":(exclude)benchmarks/f0", ":(exclude)tests/test_f0_*")
    if _git("diff", "--quiet", commit, "--", *paths).returncode != 0:
        print(f"FAIL --emit refused: the tree differs from {commit} in what the runs read")
        return 1
    registered = json.loads(REGISTRY.read_text(encoding="utf-8"))
    raw: dict[str, dict[str, Any]] = {}
    corpus_identity.runs(raw=raw)
    a0 = {run: f0_diff.encode(fields) for run, fields in raw.items()}
    document, refusals = build(a0, registered["measures"]["M4"], list(raw), commit)
    if document is not None:
        ANCHORS.write_text(text(document), encoding="utf-8", newline="\n")
        print(f"PASS wrote {ANCHORS.relative_to(ROOT)} (A0 at {commit})")
    return _finish(document, refusals)


def rebuild() -> tuple[dict[str, Any] | None, list[str], int]:
    """`(document, refusals, runs)`: the file rebuilt from the anchor sources and the committed A0
    values, without solving (A0 never moves, D4.2(f))."""
    old = json.loads(ANCHORS.read_text(encoding="utf-8"))
    registered = json.loads(REGISTRY.read_text(encoding="utf-8"))
    a0 = {run: entry["a0"] for run, entry in old["runs"].items()}
    import corpus_identity  # noqa: PLC0415

    runs = [f"{s}/{n}" for s, n in corpus_identity.run_corpus()]
    missing = sorted(set(runs) - set(a0))
    if missing:
        return None, [f"anchors.json has no A0 for {', '.join(missing)}"], len(runs)
    # A0 is checked against the registry it was recorded from: the oldest re-pin's base (D4.2(f)).
    document, refusals = build(a0, _a0_registry(registered)["M4"], runs, old["a0_commit"])
    return document, refusals, len(runs)


def refresh() -> int:
    """`--refresh`: write the rebuild, for a change of the anchor sources (A0 is kept)."""
    document, refusals, runs = rebuild()
    code = _finish(document, refusals)
    if document is not None:
        ANCHORS.write_text(text(document), encoding="utf-8", newline="\n")
        print(f"PASS rewrote {ANCHORS.relative_to(ROOT)} from the committed A0 ({runs} runs)")
    return code


def check() -> int:
    committed = ANCHORS.read_text(encoding="utf-8")
    document, refusals, runs = rebuild()
    code = _finish(document, refusals)
    if document is None:
        return code
    if text(document) != committed:
        print("FAIL anchors.json differs from its rebuild")
        return 1
    print(f"PASS anchors.json reproduces byte for byte ({runs} runs)")
    return check_identity()


def emit_identity() -> int:
    """D4.4's registered members (`benchmarks/f0/m6-identity.json`), without a re-pin: refused
    unless every committed sample entry re-keyed from them gives its registered key bitwise."""
    import corpus_identity  # noqa: PLC0415

    registered = json.loads(REGISTRY.read_text(encoding="utf-8"))
    try:
        document = corpus_identity.m6_identity_document(registered["measures"]["M6"])
    except ValueError as error:
        print(f"FAIL --emit-identity refused: {error}")
        return 1
    corpus_identity.write_m6_identity(document)
    print(
        f"PASS wrote {corpus_identity.M6_IDENTITY.relative_to(ROOT)} "
        f"({len(document['members'])} sample keys re-keyed to the registered keys)"
    )
    return 0


def check_identity() -> int:
    """The stored members re-key every committed sample entry to its registered key, and stand
    for the committed sample's bytes."""
    import corpus_identity  # noqa: PLC0415

    stored = json.loads(corpus_identity.M6_IDENTITY.read_text(encoding="utf-8"))
    registered = json.loads(REGISTRY.read_text(encoding="utf-8"))["measures"]["M6"]
    sample = corpus_identity.M6_SAMPLE
    if stored["sample_sha256"] != corpus_identity.sha256(sample.read_bytes()):
        print("FAIL m6-identity.json stands for other m6-requests.json bytes")
        return 1
    keys = corpus_identity.m6_sample(sample, stored["members"])
    wrong = sorted(k for k, v in keys.items() if registered.get(k) != v)
    if wrong or len(keys) != len(stored["members"]):
        print(f"FAIL m6-identity.json does not re-key {len(wrong)} sample keys (first {wrong[:1]})")
        return 1
    print(f"PASS m6-identity.json re-keys {len(keys)} sample keys to the registered keys")
    return 0


def _a0_registry(registered: Mapping[str, Any]) -> Mapping[str, Any]:
    """The M4 measures A0 was recorded against. Until the first re-pin that is the registry's own;
    after one, the registry at A0's commit (`git show`)."""
    if not registered.get("repins"):
        own: Mapping[str, Any] = registered["measures"]
        return own
    old = json.loads(ANCHORS.read_text(encoding="utf-8"))["a0_commit"]
    shown = subprocess.run(
        ["git", "show", f"{old}:benchmarks/f0/corpus.json", "--"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    measures: Mapping[str, Any] = json.loads(shown)["measures"]
    return measures


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--emit", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--emit-identity", action="store_true", help="D4.4's members, no solve")
    mode.add_argument("--refresh", action="store_true", help="rewrite from the committed A0")
    parser.add_argument("--at", default="HEAD", help="--emit: the main commit A0 stands for")
    arguments = parser.parse_args(argv)
    if arguments.emit:
        # As `corpus_identity.main`: single-threaded, set before numpy is first imported.
        if "numpy" not in sys.modules:
            os.environ.update(dict.fromkeys(THREAD_VARIABLES, "1"))
        return emit(arguments.at)
    if arguments.emit_identity:
        return emit_identity()
    if arguments.refresh:
        return refresh()
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
