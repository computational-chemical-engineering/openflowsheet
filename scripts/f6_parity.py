"""ADR 0065 D17 retirement rule (E-F6-20): the legacy families at parity, from step 1's record.

    python scripts/f6_parity.py --write   # writes benchmarks/f6/parity.json and its constant
    python scripts/f6_parity.py --check   # regenerates both in memory and compares

D17: a legacy family is at parity iff every unit of the family has a map entry
(`benchmarks/f6/equivalence-map.yaml`) and passes step 1 on all its corpus cases and its matrix
triples. Read here, per family (the model id's prefix; the units are
`application.model_signatures.MODEL_SIGNATURES`'): every unit mapped; every corpus case
(`docs/derivations/scripts/f6wo6_corpus.json`) holding a unit of the family `compared` and
step-1 equivalent in `benchmarks/f6/equivalence.json` (a pending case blocks); every unit held by at
least one `compared` case (review S2: a unit with none blocks `no_case(<unit>)` rather than passing
"on all its corpus cases" vacuously; each unit's count is recorded). Which coverage-matrix
triples are "its matrix triples" D17 does not spell out: the script reads them only for a family
that passes the other legs, and there it stops (`FAIL`) for a design-lane reading rather than
claiming parity on part of the rule. A family at parity is closed: `units_v2.binding.admit`
refuses its units `legacy_family_closed(<family>, <std model>)` in a v2 revision, reading the
generated `src/openflowsheet/units_v2/parity.py` (`CLOSED_MODELS`, DECISION F6WO6-10).

ADR 0065 Amendment 10 (7) (R-1125, prospective): a `compared` case listed in `LEGACY_REFUSALS`
whose std leg is `VERIFIED` and whose step-1 legacy leg ends in exactly its registered verdict and
refusal is `legacy_refused` (`case_status`; a std leg that is not `VERIFIED` is `refused`): both
legs' outcomes are recorded under the family's `legacy_refused`, and the case neither counts toward
a unit's `compared` count nor blocks. A listed case whose legacy leg ends otherwise is judged as any
other case. `benchmarks/f6/equivalence.json` (the trial's A1 record) is read, never rewritten.
`--check` fails when either committed file differs from the regenerated one. Each mode prints one
summary line and exits 0 only on success.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import yaml

ROOT: Final = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

CORPUS: Final = ROOT / "docs" / "derivations" / "scripts" / "f6wo6_corpus.json"
EQUIVALENCE: Final = ROOT / "benchmarks" / "f6" / "equivalence.json"
MAP: Final = ROOT / "benchmarks" / "f6" / "equivalence-map.yaml"
TABLE: Final = ROOT / "benchmarks" / "f6" / "parity.json"
CONSTANT: Final = ROOT / "src" / "openflowsheet" / "units_v2" / "parity.py"
FORMAT: Final = "openflowsheet-f6-parity-v1"


# ADR 0065 Amendment 10 (7): case -> (registration, the legacy leg's verdict, its refusal).
LEGACY_REFUSALS: Final[Mapping[str, tuple[str, str, str]]] = {
    "S11-GP-M2": (
        "S11.A81",
        "INITIALIZATION_FAILED",
        "initializer_failed(M): isentropic_state_two_phase(M)",
    ),
}


class ParityReadingError(RuntimeError):
    """A family passes the map and step-1 legs: its matrix-triple leg needs a design-lane
    reading."""


def _read(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text) if path.suffix == ".yaml" else json.loads(text)


def _legacy_refused(rid: str, step1: Mapping[str, Any]) -> bool:
    """Amendment 10 (7), L07-SPEC1 2.3: the case is listed (iii), its std leg is `VERIFIED` (ii)
    and its legacy leg (step 1's second verdict) ends in exactly the registered verdict and
    refusal (i)."""
    registered = LEGACY_REFUSALS.get(rid)
    if registered is None:
        return False
    _, verdict, refusal = registered
    verdicts = step1.get("verdicts", [])
    return list(verdicts) == ["VERIFIED", verdict] and refusal in step1.get("refusals", [])


def case_status(rid: str, step1: Mapping[str, Any]) -> str:
    """A compared case's one status (L07-SPEC1 G4.1): `equivalent`; `refused` when its std leg is
    not `VERIFIED` (2.3); `legacy_refused`; else `not_equivalent`."""
    if step1["equivalent"]:
        return "equivalent"
    if step1.get("verdicts", ["VERIFIED"])[0] != "VERIFIED":
        return "refused"
    return "legacy_refused" if _legacy_refused(rid, step1) else "not_equivalent"


def family_entry(
    units: Sequence[str],
    models: Mapping[str, Any],
    corpus: Sequence[Mapping[str, Any]],
    results: Mapping[str, Any],
) -> dict[str, Any]:
    """One family's record: its units, the unmapped ones, each unit's count of `compared`
    cases, each case's step-1 outcome, parity."""
    unmapped = [unit for unit in units if unit not in models]
    compared = dict.fromkeys(units, 0)
    cases: dict[str, str] = {}
    refused: dict[str, dict[str, Any]] = {}
    for case in corpus:
        if not set(units) & set(case["models"]):
            continue
        rid = case["revision_id"]
        if case["status"] != "compared":
            cases[rid] = case["status"]
            continue
        step1 = results[rid]["step1"]
        cases[rid] = case_status(rid, step1)
        if cases[rid] == "legacy_refused":
            refused[rid] = {
                "registration": LEGACY_REFUSALS[rid][0],
                "verdicts": list(step1["verdicts"]),
                "refusals": list(step1["refusals"]),
            }
            continue
        for unit in set(units) & set(case["models"]):
            compared[unit] += 1
    blocking = (
        [f"unmapped({unit})" for unit in unmapped]
        + [f"no_case({unit})" for unit, count in compared.items() if count == 0]
        + [
            f"{rid}: {outcome}"
            for rid, outcome in cases.items()
            if outcome not in ("equivalent", "legacy_refused")
        ]
    )
    if not blocking:
        raise ParityReadingError("matrix-triple leg of D17's parity needs a design-lane reading")
    return {
        "units": list(units),
        "unmapped": unmapped,
        "compared_cases": compared,
        "cases": cases,
        "legacy_refused": refused,
        "matrix_triples": "not read: an earlier leg blocks",
        "parity": False,
        "blocking": blocking,
        "std": {unit: models[unit]["std"] for unit in units if unit in models},
    }


def table() -> dict[str, Any]:
    from openflowsheet.application.model_signatures import MODEL_SIGNATURES

    models = _read(MAP)["models"]
    corpus = _read(CORPUS)["cases"]
    results = _read(EQUIVALENCE)["cases"]
    families: dict[str, list[str]] = {}
    for model in sorted(MODEL_SIGNATURES):
        families.setdefault(model.split(".", 1)[0], []).append(model)
    entries = {
        family: family_entry(units, models, corpus, results)
        for family, units in sorted(families.items())
    }
    closed = sorted(family for family, entry in entries.items() if entry["parity"])
    return {
        "format": FORMAT,
        "inputs": [path.relative_to(ROOT).as_posix() for path in (MAP, CORPUS, EQUIVALENCE)],
        "families": entries,
        "closed": closed,
    }


def render_table(document: Mapping[str, Any]) -> str:
    return json.dumps(document, indent=1, sort_keys=True) + "\n"


def render_constant(document: Mapping[str, Any]) -> str:
    closed = [
        (unit, family, std)
        for family in document["closed"]
        for unit, std in sorted(document["families"][family]["std"].items())
    ]
    lines = [
        '"""GENERATED by `scripts/f6_parity.py --write`; do not edit (ADR 0065 D17, E-F6-20). The',
        "legacy models of the families at parity, each with its family and `std.*` counterpart:",
        "`units_v2.binding.admit` refuses an instance of one `legacy_family_closed(<family>,",
        '<std model>)`. The record is `benchmarks/f6/parity.json`."""',
        "",
        "from __future__ import annotations",
        "",
        "from collections.abc import Mapping",
        "from typing import Final",
        "",
    ]
    head = "CLOSED_MODELS: Final[Mapping[str, tuple[str, str]]] = {"
    if closed:
        lines += [head, *(f'    "{u}": ("{f}", "{s}"),' for u, f, s in closed), "}", ""]
    else:
        lines += [head + "}", ""]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        document = table()
    except ParityReadingError as error:
        print(f"FAIL f6_parity: {error}")
        return 1
    expected = {TABLE: render_table(document), CONSTANT: render_constant(document)}
    summary = f"{len(document['families'])} families, closed {document['closed']}"
    if args.write:
        for path, text in expected.items():
            path.write_text(text, encoding="utf-8")
        print(f"PASS f6_parity --write: {summary}")
        return 0
    stale = [
        str(path.relative_to(ROOT))
        for path, text in expected.items()
        if not path.is_file() or path.read_text(encoding="utf-8") != text
    ]
    if stale:
        print(f"FAIL f6_parity --check: stale {stale} ({summary})")
        return 1
    print(f"PASS f6_parity --check: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
