#!/usr/bin/env python3
"""Count the registered scientifically distinct cases and cross-implementation comparisons.

The definitions are those of ``docs/roadmap/1.0-contract-draft.md`` section 3 (rows C08 and C09).
The rows are in ``benchmarks/case-census.yaml``. ``--check`` verifies every source and prints one
summary line; without it the per-family table and the counts are printed as well.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "case-census.yaml"
KEY = ("components", "topology", "method", "specification", "regime")
FIELDS = ("id", "family", *KEY, "expectation", "level", "status", "source")
STATUSES = ("counted", "unsure", "excluded", "refusal")
EXPECTATIONS = ("analytic", "independent", "reference_tool", "self_generated", "unknown")

Row = dict[str, Any]
Key = tuple[str, ...]


def source_error(source: str, token: str, root: Path) -> str | None:
    """``file:line`` must exist and the line must hold the token."""
    name, _, number = source.rpartition(":")
    path = root / name
    if not number.isdigit() or not path.is_file():
        return f"no such source {source}"
    lines = path.read_text(encoding="utf-8").splitlines()
    if not 0 < int(number) <= len(lines):
        return f"line out of range {source}"
    return None if token in lines[int(number) - 1] else f"{source} does not hold {token!r}"


def comparison_errors(row: Row, root: Path) -> list[str]:
    errors = []
    for item in row.get("comparisons", []):
        # A row of a comparison table names its case or fixture; a verdict document names its tool.
        error = source_error(item["source"], item.get("token", row["id"]), root)
        if error:
            errors.append(f"{row['id']}: comparison: {error}")
        if item["verdict"] != "AGREE" or not item["tolerance"] or not item["implementation"]:
            errors.append(f"{row['id']}: a comparison needs a tool, a tolerance and AGREE")
    return errors


def row_errors(row: Row, root: Path) -> list[str]:
    missing = [field for field in FIELDS if not row.get(field)]
    if missing:
        return [f"{row.get('id')}: missing {', '.join(missing)}"]
    errors = []
    if row["status"] not in STATUSES or row["expectation"] not in EXPECTATIONS:
        errors.append(f"{row['id']}: unknown status or expectation")
    if row["status"] == "counted" and row["expectation"] in ("self_generated", "unknown"):
        errors.append(f"{row['id']}: counted without an analytic or independent expectation")
    error = source_error(row["source"], row.get("token", row["id"]), root)
    if error:
        errors.append(f"{row['id']}: {error}")
    return errors + comparison_errors(row, root)


def check(rows: Sequence[Row], root: Path = ROOT) -> list[str]:
    errors = [error for row in rows for error in row_errors(row, root)]
    ids = [row.get("id") for row in rows]
    errors += [f"{name}: duplicate id" for name in sorted({i for i in ids if ids.count(i) > 1})]
    return errors


def key_of(row: Row) -> Key:
    return tuple(str(row[field]) for field in KEY)


def pairs(rows: Sequence[Row], keys: set[Key]) -> set[tuple[Key, str]]:
    """The (distinct case, implementation) pairs on the given cases."""
    return {
        (key_of(row), item["implementation"])
        for row in rows
        if key_of(row) in keys
        for item in row.get("comparisons", [])
    }


def census(rows: Sequence[Row]) -> dict[str, Any]:
    counted = {key_of(r): r["family"] for r in reversed(rows) if r["status"] == "counted"}
    unsure = {
        key_of(r): r["family"]
        for r in reversed(rows)
        if r["status"] == "unsure" and key_of(r) not in counted
    }
    sure = pairs(rows, set(counted))
    either = pairs(rows, set(unsure)) - sure
    return {
        "counted": counted,
        "unsure": unsure,
        "refusals": sum(r["status"] == "refusal" for r in rows),
        "pairs": sure,
        "unsure_pairs": either,
        "compared_families": sorted({counted[key] for key, _ in sure}),
        "implementations": sorted({tool for _, tool in sure}),
    }


def summary(result: dict[str, Any]) -> str:
    return (
        f"census: distinct cases {len(result['counted'])}/100 "
        f"(+{len(result['unsure'])} unsure), "
        f"comparisons {len(result['pairs'])}/25 (+{len(result['unsure_pairs'])} unsure), "
        f"families compared {len(result['compared_families'])}/5, "
        f"implementations {len(result['implementations'])}/2 "
        f"({', '.join(result['implementations'])}), refusal rows {result['refusals']}"
    )


def table(result: dict[str, Any]) -> str:
    families = sorted({*result["counted"].values(), *result["unsure"].values()})
    lines = ["family | distinct | unsure | pairs | unsure pairs"]
    for family in families:
        counts = [sum(v == family for v in result[name].values()) for name in ("counted", "unsure")]
        for name, owner in (("pairs", "counted"), ("unsure_pairs", "unsure")):
            counts.append(sum(result[owner][key] == family for key, _ in result[name]))
        lines.append(" | ".join([family, *map(str, counts)]))
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify sources, print one line")
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args(argv)
    rows = yaml.safe_load(args.data.read_text(encoding="utf-8"))["rows"]
    errors = check(rows)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"census: FAIL, {len(errors)} errors", file=sys.stderr)
        return 1
    result = census(rows)
    if not args.check:
        print(table(result))
    print(summary(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
