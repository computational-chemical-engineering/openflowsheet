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
"on all its corpus cases" vacuously; each unit's count is recorded); every matrix triple of the
family `equivalent`. Its matrix triples (F6-SAT ruling 2, `docs/derivations/F6-SAT-rulings.md`
section 8) are the pairs (u, b) of a mapped unit u of the family and a legacy provider b that
`MODEL_BASES[u]` admits, whose row (`std(u)`, `mat-v1`, M') of `coverage-matrix.json` is `built`,
M' being b's composed counterpart (`coverage_matrix.counterparts`). A pair is `equivalent` when
that row is `VERIFIED` and at least one `compared` corpus case holding u on M' is; `legacy_refused`
when its only such cases are (it neither counts nor blocks); otherwise it blocks,
`triple(<u>, <b>): no_case` or the row's or the case's status. A `VERIFIED` row alone compares
`std.*` with nothing and blocks. The pairs are listed for every family. No family is at parity
today. A family at parity is closed: `units_v2.binding.admit` refuses its units
`legacy_family_closed(<family>, <std model>)` in a v2 revision, reading the generated
`src/openflowsheet/units_v2/parity.py` (`CLOSED_MODELS`, DECISION F6WO6-10).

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
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any, Final, NamedTuple

import yaml

ROOT: Final = Path(__file__).resolve().parents[1]
for _path in (ROOT / "src", ROOT / "scripts"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

CORPUS: Final = ROOT / "docs" / "derivations" / "scripts" / "f6wo6_corpus.json"
EQUIVALENCE: Final = ROOT / "benchmarks" / "f6" / "equivalence.json"
MAP: Final = ROOT / "benchmarks" / "f6" / "equivalence-map.yaml"
TABLE: Final = ROOT / "benchmarks" / "f6" / "parity.json"
COVERAGE: Final = ROOT / "benchmarks" / "f6" / "coverage-matrix.json"
#: Where `MODEL_BASES` is written (ruling 2).
BASES: Final = ROOT / "src" / "openflowsheet" / "application" / "model_signatures.py"
CONSTANT: Final = ROOT / "src" / "openflowsheet" / "units_v2" / "parity.py"
FORMAT: Final = "openflowsheet-f6-parity-v1"


#: The case and triple statuses that do not block parity.
PASSING: Final = ("equivalent", "legacy_refused")
# ADR 0065 Amendment 10 (7): case -> (registration, the legacy leg's verdict, its refusal).
LEGACY_REFUSALS: Final[Mapping[str, tuple[str, str, str]]] = {
    "S11-GP-M2": (
        "S11.A81",
        "INITIALIZATION_FAILED",
        "initializer_failed(M): isentropic_state_two_phase(M)",
    ),
}


def _read(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text) if path.suffix == ".yaml" else json.loads(text)


class Matrix(NamedTuple):
    """What ruling 2 reads: `MODEL_BASES`, the composed counterpart of each legacy provider and
    the `built` coverage rows' verdicts (`matrix_rows`)."""

    bases: Mapping[str, Collection[str]]
    counterparts: Mapping[str, str]
    rows: Mapping[tuple[str, str], str]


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


def matrix_rows(rows: Sequence[Mapping[str, Any]]) -> dict[tuple[str, str], str]:
    """The `built` rows of `coverage-matrix.json`: (std unit, method) -> its case's status."""
    return {
        (row["unit"], row["method"]): row["case"]["status"] if row["case"] else "no_case"
        for row in rows
        if row["class"] == "built" and row["definition"] == "mat-v1"
    }


def triple_status(verdict: str, outcomes: Sequence[str]) -> str:
    """Ruling 2: one triple's status from its coverage row's `verdict` and the `case_status` of
    each `compared` case holding the unit on the counterpart (module docstring)."""
    if verdict != "VERIFIED":
        return verdict
    if "equivalent" in outcomes:
        return "equivalent"
    judged = [outcome for outcome in outcomes if outcome != "legacy_refused"]
    return judged[0] if judged else "legacy_refused" if outcomes else "no_case"


def matrix_triples(
    units: Sequence[str],
    models: Mapping[str, Any],
    corpus: Sequence[Mapping[str, Any]],
    cases: Mapping[str, str],
    matrix: Matrix,
) -> list[dict[str, str]]:
    """The family's matrix triples T(F) with each status, in model and provider order."""
    found = []
    for unit in units:
        for provider in sorted(matrix.bases.get(unit, ())) if unit in models else ():
            method = matrix.counterparts.get(provider, "")
            verdict = matrix.rows.get((models[unit]["std"], method))
            if verdict is None:  # no counterpart, or no built row: not the family's
                continue
            outcomes = [
                cases[case["revision_id"]]
                for case in corpus
                if case["status"] == "compared"
                and unit in case["models"]
                and case["std_method"] == method
            ]
            status = triple_status(verdict, outcomes)
            found.append({"unit": unit, "provider": provider, "status": status})
    return found


def family_entry(
    units: Sequence[str],
    models: Mapping[str, Any],
    corpus: Sequence[Mapping[str, Any]],
    results: Mapping[str, Any],
    matrix: Matrix,
) -> dict[str, Any]:
    """One family's record: its units, the unmapped ones, each unit's count of `compared`
    cases, each case's step-1 outcome, its matrix triples, parity."""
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
    triples = matrix_triples(units, models, corpus, cases, matrix)
    blocking = (
        [f"unmapped({unit})" for unit in unmapped]
        + [f"no_case({unit})" for unit, count in compared.items() if count == 0]
        + [f"{rid}: {outcome}" for rid, outcome in cases.items() if outcome not in PASSING]
        + [
            f"triple({t['unit']}, {t['provider']}): {t['status']}"
            for t in triples
            if t["status"] not in PASSING
        ]
    )
    return {
        "units": list(units),
        "unmapped": unmapped,
        "compared_cases": compared,
        "cases": cases,
        "legacy_refused": refused,
        "matrix_triples": triples,
        "parity": not blocking,
        "blocking": blocking,
        "std": {unit: models[unit]["std"] for unit in units if unit in models},
    }


def read_matrix() -> Matrix:
    """The committed coverage rows, `MODEL_BASES` and the built-in registry's counterparts."""
    import coverage_matrix as cm

    from openflowsheet.application.model_signatures import MODEL_BASES

    methods = cm._builtin_registry().descriptors(("property_method",))  # noqa: SLF001
    return Matrix(MODEL_BASES, cm.counterparts(methods), matrix_rows(_read(COVERAGE)["rows"]))


def table() -> dict[str, Any]:
    from openflowsheet.application.model_signatures import MODEL_SIGNATURES

    models = _read(MAP)["models"]
    corpus = _read(CORPUS)["cases"]
    results = _read(EQUIVALENCE)["cases"]
    matrix = read_matrix()
    families: dict[str, list[str]] = {}
    for model in sorted(MODEL_SIGNATURES):
        families.setdefault(model.split(".", 1)[0], []).append(model)
    entries = {
        family: family_entry(units, models, corpus, results, matrix)
        for family, units in sorted(families.items())
    }
    closed = sorted(family for family, entry in entries.items() if entry["parity"])
    return {
        "format": FORMAT,
        "inputs": [
            path.relative_to(ROOT).as_posix()
            for path in (MAP, CORPUS, EQUIVALENCE, BASES, COVERAGE)
        ],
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
    document = table()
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
