"""F6-WO2 (ADR 0065 D16): the coverage matrix, its verdict table.

    python scripts/coverage_matrix.py --write   # writes benchmarks/f6/coverage-matrix.json
    python scripts/coverage_matrix.py --check   # regenerates it in memory and compares

Each prints one summary line, writes every row to the log (`--log`, default
`<tmpdir>/coverage-matrix.log`) and exits 0 only on success.

**Axes** (D16): every registered v2 `unit_model` (payload `manifest_format`
`openflowsheet-unit-manifest-v2`) with `execution.class: native` × every registered
`property_method` × the definitions the unit accepts among D16's two, `nTP-v1` and the template
`mat-v1`: those a `conn:` token of its `requires` (unit-level or a side's) names, both when it
names none (build decision WO2-3). The registry is the built-in one
(`Registry.build(builtin_tables=discovery.builtin_tables())`, E-F1-5's: no installed extension
enters a committed table). Rows are sorted by (unit id, unit version, method id, method version,
definition).

**Verdict** of a triple: D5's per-side admission (`units_v2.admission.admit_sides`) with every
side bound to (method, definition): in 0.6 every side of an instance takes the default method set
(D5). A row holds `admitted` and the refusal `{code, params}`; notices are left out (they move with
evidence and stability, not with admission).

**Check:** the committed table equals the regenerated one, and every refusal carries a catalogued
code (D16: "CI fails ... on an untyped refusal"). The generated cases of admitted triples (the
bases file, `VERIFIED`) are F6-WO5's; the summary counts the admitted triples that will need them.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
TABLE: Final = ROOT / "benchmarks" / "f6" / "coverage-matrix.json"
TABLE_FORMAT: Final = "openflowsheet-coverage-matrix-v1"
#: D16's definition axis: the legacy definition and the material template.
DEFINITIONS: Final = ("nTP-v1", "mat-v1")
NATIVE: Final = "native"


def _v2_native(unit: Any) -> bool:
    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    payload = unit.payload
    return bool(
        payload.get("manifest_format") == MANIFEST_FORMAT
        and payload.get("execution", {}).get("class") == NATIVE
    )


def accepted_definitions(unit: Any) -> tuple[str, ...]:
    """The definitions of `DEFINITIONS` a `conn:` token of the unit's `requires` (unit-level or a
    side's) names; all of them when it names none."""
    clauses = [
        *unit.requires,
        *(c for side in unit.payload.get("sides", ()) for c in side["requires"]),
    ]
    named = {
        token.split(":")[1] for clause in clauses for token in clause if token.startswith("conn:")
    }
    found = tuple(name for name in DEFINITIONS if name in named)
    return found if named else DEFINITIONS


def verdict_rows(registry: Any) -> list[dict[str, Any]]:
    """Every (unit, method, definition) verdict on the axes, sorted."""
    from openflowsheet.units_v2.admission import admit_sides, side_ids

    units = [unit for unit in registry.descriptors(("unit_model",)) if _v2_native(unit)]
    methods = registry.descriptors(("property_method",))
    definitions = {
        entry.id: entry
        for entry in registry.descriptors(("connection_definition",))
        if entry.id in DEFINITIONS
    }
    rows = []
    for unit in units:
        for method in methods:
            for name in accepted_definitions(unit):
                definition = definitions[name]
                verdict = admit_sides(unit, {side: (method, definition) for side in side_ids(unit)})
                rows.append(
                    {
                        "unit": unit.id,
                        "unit_version": unit.version,
                        "method": method.id,
                        "method_version": method.version,
                        "definition": name,
                        "admitted": verdict.admitted,
                        "refusal": None
                        if verdict.refusal is None
                        else verdict.refusal.as_document(),
                    }
                )
    return rows


def table_document(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {"table_format": TABLE_FORMAT, "rows": [dict(row) for row in rows]}


def render(document: Mapping[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def untyped(rows: Iterable[Mapping[str, Any]], catalogued: Any) -> list[str]:
    """The rows refused without a catalogued code, as `unit/method/definition: <code>`."""
    found = []
    for row in rows:
        code = None if row["refusal"] is None else row["refusal"]["code"]
        if not row["admitted"] and (code is None or code not in catalogued):
            found.append(f"{row['unit']}/{row['method']}/{row['definition']}: {code}")
    return found


def _builtin_registry() -> Any:
    from openflowsheet.registry import Registry, discovery

    return Registry.build(builtin_tables=discovery.builtin_tables())


def _counts(registry: Any, rows: Sequence[Mapping[str, Any]]) -> str:
    units = sum(1 for unit in registry.descriptors(("unit_model",)) if _v2_native(unit))
    methods = len(registry.descriptors(("property_method",)))
    admitted = sum(1 for row in rows if row["admitted"])
    return (
        f"{len(rows)} triples ({units} v2 native units x {methods} methods x accepted definitions; "
        f"{admitted} admitted, cases: F6-WO5; {len(rows) - admitted} refused)"
    )


def _log(path: Path, rows: Sequence[Mapping[str, Any]], lines: Iterable[str]) -> None:
    body = [
        f"{row['unit']} {row['unit_version']} | {row['method']} {row['method_version']} | "
        f"{row['definition']} | "
        + ("admitted" if row["admitted"] else json.dumps(row["refusal"], sort_keys=True))
        for row in rows
    ]
    path.write_text("\n".join([*body, *lines]) + "\n", encoding="utf-8")


def run(mode: str, log: Path, table: Path = TABLE) -> int:
    from openflowsheet.messages.catalogue import CATALOGUE

    registry = _builtin_registry()
    rows = verdict_rows(registry)
    text = render(table_document(rows))
    problems = [f"untyped refusal {item}" for item in untyped(rows, CATALOGUE)]
    if mode == "write":
        table.parent.mkdir(parents=True, exist_ok=True)
        table.write_text(text, encoding="utf-8", newline="\n")
    elif not table.is_file():
        problems.append(f"{table.relative_to(ROOT)} is missing (run --write)")
    elif table.read_text(encoding="utf-8") != text:
        problems.append(f"{table.relative_to(ROOT)} differs from the regenerated table")
    _log(log, rows, problems)
    verdict = "FAIL" if problems else ("written" if mode == "write" else "clean")
    detail = f"; {len(problems)} problems: {problems[0]}" if problems else ""
    print(f"coverage_matrix --{mode}: {verdict}, {_counts(registry, rows)}{detail}; log {log}")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument(
        "--log", type=Path, default=Path(tempfile.gettempdir()) / "coverage-matrix.log"
    )
    arguments = parser.parse_args(argv)
    return run("write" if arguments.write else "check", arguments.log)


if __name__ == "__main__":
    sys.exit(main())
