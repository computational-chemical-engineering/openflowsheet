#!/usr/bin/env python3
"""Count the registered scientifically distinct cases and cross-implementation comparisons.

The definitions are those of ``docs/roadmap/1.0-contract-draft.md`` section 3 (rows C08 and C09)
as read by ``docs/roadmap/1.0-census-ruling.md`` (its defaults, not yet approved by the user).
The rows are in ``benchmarks/case-census.yaml``. ``--check`` verifies every source and prints the
summary line and three lines of what is not counted; without it the tables are printed as well.
"""

from __future__ import annotations

import argparse
import json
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
#: The closed list of the ruling, section 2.
CASE_FAMILIES = (
    "dynamics",
    "optimisation",
    "thermal and power",
    "recycle and heat-coupled networks",
    "staged and packed separation",
    "reactors",
    "single-pass units and trains",
)
#: How a row is solved; only a revision is a user's route (ruling, CR-4).
ROUTES = ("revision", "rows", "kernel")
#: A comparison's recorded verdict; only the first is counted, the others are listed.
VERDICTS = ("AGREE", "DISAGREE", "NOT_COMPARABLE")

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
        if item["verdict"] not in VERDICTS or not item["tolerance"] or not item["implementation"]:
            errors.append(f"{row['id']}: a comparison needs a tool, a tolerance and a verdict")
    return errors


def route_errors(row: Row, root: Path) -> list[str]:
    """A record with a ``path`` of its own must show the row's route, or the row names the test
    that does."""
    test = row.get("route_test")
    if test is not None:
        return [] if (root / test).is_file() else [f"{row['id']}: no such route_test {test}"]
    records = {
        root / Path(item["source"].rpartition(":")[0]).parent / "results" / f"ours-{row['id']}.json"
        for item in row.get("comparisons", [])
    }
    paths = {
        json.loads(record.read_text(encoding="utf-8")).get("path")
        for record in records
        if record.is_file()
    }
    return [
        f"{row['id']}: route {row.get('route')!r}, but its record says path {path!r}"
        for path in sorted(paths - {None, row.get("route")})
    ]


def is_idas(item: Row) -> bool:
    """IDAS integrates our rows: a solver of the same equations, never an implementation."""
    return str(item.get("implementation", "")).upper().startswith("IDAS")


def ruling_errors(row: Row) -> list[str]:
    errors = []
    may_be_case = row["status"] in ("counted", "unsure")
    if (may_be_case or "case_family" in row) and row.get("case_family") not in CASE_FAMILIES:
        errors.append(f"{row['id']}: unknown case_family {row.get('case_family')!r}")
    if may_be_case and not isinstance(row.get("real_components"), bool):
        errors.append(f"{row['id']}: real_components must be true or false")
    if "route" in row and row["route"] not in ROUTES:
        errors.append(f"{row['id']}: unknown route {row['route']!r}")
    if row["status"] == "counted" and row.get("route") != "revision":
        errors.append(f"{row['id']}: counted with route {row.get('route')!r}, not 'revision'")
    if any(is_idas(item) for item in row.get("comparisons", [])):
        errors.append(f"{row['id']}: IDAS is not an implementation")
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
    return errors + ruling_errors(row) + route_errors(row, root) + comparison_errors(row, root)


def check(rows: Sequence[Row], root: Path = ROOT) -> list[str]:
    errors = [error for row in rows for error in row_errors(row, root)]
    ids = [row.get("id") for row in rows]
    errors += [f"{name}: duplicate id" for name in sorted({i for i in ids if ids.count(i) > 1})]
    return errors


def other_errors(document: Row, root: Path = ROOT) -> list[str]:
    """The two blocks that are reported beside the comparisons and never counted."""
    errors = []
    ids = {row.get("id") for row in document["rows"]}
    for item in [*document["independent_solver"], *document["property_comparisons"]]:
        error = source_error(item["source"], item["token"], root)
        if error:
            errors.append(error)
        errors += [f"{case}: no such row" for case in item.get("cases", []) if case not in ids]
    if any(is_idas(item) for item in document["property_comparisons"]):
        errors.append("property_comparisons: IDAS is not an implementation")
    return errors


def key_of(row: Row) -> Key:
    return tuple(str(row[field]) for field in KEY)


def pairs(rows: Sequence[Row], status: str, keys: set[Key]) -> set[tuple[Key, str]]:
    """The agreeing (distinct case, implementation) pairs of the rows with ``status``."""
    return {
        (key_of(row), item["implementation"])
        for row in rows
        if row["status"] == status and key_of(row) in keys
        for item in row.get("comparisons", [])
        if item["verdict"] == "AGREE"
    }


def census(rows: Sequence[Row]) -> dict[str, Any]:
    counted = {key_of(r): r["case_family"] for r in reversed(rows) if r["status"] == "counted"}
    unsure = {
        key_of(r): r["case_family"]
        for r in reversed(rows)
        if r["status"] == "unsure" and key_of(r) not in counted
    }
    sure = pairs(rows, "counted", set(counted))
    either = pairs(rows, "unsure", set(unsure)) - sure
    return {
        "counted": counted,
        "unsure": unsure,
        "refusals": sum(r["status"] == "refusal" for r in rows),
        "pairs": sure,
        "unsure_pairs": either,
        "compared_families": sorted({counted[key] for key, _ in sure}),
        "implementations": sorted({tool for _, tool in sure}),
        "real": {key_of(r) for r in rows if r.get("real_components") is True},
    }


def summary(result: dict[str, Any]) -> str:
    real_cases = len(result["real"] & set(result["counted"]))
    real_pairs = sum(key in result["real"] for key, _ in result["pairs"])
    return (
        f"census: distinct cases {len(result['counted'])}/100 "
        f"({real_cases} on real components; +{len(result['unsure'])} unsure), "
        f"comparisons {len(result['pairs'])}/25 "
        f"({real_pairs} on real components; +{len(result['unsure_pairs'])} unsure), "
        f"families compared {len(result['compared_families'])}/5, "
        f"implementations {len(result['implementations'])}/2 "
        f"({', '.join(result['implementations'])}), refusal rows {result['refusals']}"
    )


def not_agreeing(rows: Sequence[Row]) -> str:
    """Every comparison with another verdict than AGREE, by row and tool."""
    listed = []
    for verdict in VERDICTS[1:]:
        names = [
            f"{row['id']} {item['implementation']}"
            for row in rows
            for item in row.get("comparisons", [])
            if item["verdict"] == verdict
        ]
        listed.append(f"{verdict} {len(names)} ({', '.join(names) or 'none'})")
    return f"census: comparisons listed, never counted: {'; '.join(listed)}"


def not_counted(document: Row) -> list[str]:
    problems = {case for item in document["independent_solver"] for case in item["cases"]}
    solvers = ", ".join(item["solver"] for item in document["independent_solver"])
    properties = document["property_comparisons"]
    named = "; ".join(f"{item['implementation']} {item['subject']}" for item in properties)
    return [
        f"census: independent solver of the same equations ({solvers}): "
        f"{len(problems)} dynamic problems, not comparisons",
        f"census: property comparisons, not counted: {len(properties)} ({named})",
        not_agreeing(document["rows"]),
    ]


def display(rows: Sequence[Row]) -> str:
    """The census's own groupings, a display column only."""
    counted = {key_of(r): r["family"] for r in reversed(rows) if r["status"] == "counted"}
    lines = ["grouping | distinct"]
    for name in sorted(set(counted.values())):
        lines.append(f"{name} | {sum(v == name for v in counted.values())}")
    return "\n".join(lines)


def table(result: dict[str, Any]) -> str:
    families = sorted({*result["counted"].values(), *result["unsure"].values()})
    lines = ["case family | distinct | unsure | pairs | unsure pairs"]
    for family in families:
        counts = [sum(v == family for v in result[name].values()) for name in ("counted", "unsure")]
        for name, owner in (("pairs", "counted"), ("unsure_pairs", "unsure")):
            counts.append(sum(result[owner][key] == family for key, _ in result[name]))
        lines.append(" | ".join([family, *map(str, counts)]))
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify sources, print the counts")
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args(argv)
    document = yaml.safe_load(args.data.read_text(encoding="utf-8"))
    rows = document["rows"]
    errors = check(rows) + other_errors(document)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"census: FAIL, {len(errors)} errors", file=sys.stderr)
        return 1
    result = census(rows)
    if not args.check:
        print(table(result))
        print(display(rows))
    print("\n".join([summary(result), *not_counted(document)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
