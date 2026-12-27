"""LINE07-PRISMA-WO4: the Zenodo extract `benchmarks/prisma/zenodo/` (PrISMa-registration §1.4).

    python scripts/prisma_extract.py ARCHIVES           # writes the extract and SOURCE.json
    python scripts/prisma_extract.py --check [ARCHIVES] # verifies it (PRISMA.A21)

`ARCHIVES` is the directory holding the deposit's two zip files. `--check` without it verifies the
committed bytes against `SOURCE.json`, the pinned Zenodo md5 and the rights register's row; with
it, also the archives' md5 and SHA-256 and the re-extracted bytes. Selected rows are copied as the
source's bytes (line endings included), so no number is reformatted.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from openflowsheet.records import rights  # noqa: E402

EXTRACT: Final = ROOT / "benchmarks" / "prisma" / "zenodo"
SOURCE_ID: Final = "zenodo.11244258"
DOI: Final = "10.5281/zenodo.11244258"
ATTRIBUTION: Final = (
    "Charalambous et al., Nature 632 (2024) 89-94, doi:10.1038/s41586-024-07683-8, "
    "data doi:10.5281/zenodo.11244258"
)
CONDITIONS: Final = f"CC-BY-4.0: attribute {ATTRIBUTION}"
#: The `sources` entry (ADR 0061 D3) the extract's records carry.
ENTRY: Final[Mapping[str, Any]] = {
    "version": "v2",
    "citation": ATTRIBUTION,
    "licence_stated": "CC-BY-4.0",
    "url": f"https://doi.org/{DOI}",
}
#: The Zenodo md5 of each archive (PrISMa-registration §1.4).
ZENODO_MD5: Final = {
    "KPIs_Simulated.zip": "d0c80bbc828ad1064e895f008f8704fa",
    "Material_Properties.zip": "2fe178fd3c1a0d3bdb921d2f247dfb4a",
}
MATERIALS: Final = ("Zeolite_13X", "MgMOF74", "CALF20")
#: (archive, member, rows expected): the header and the rows of `MATERIALS`.
MEMBERS: Final = (
    ("Material_Properties.zip", "Material_Properties/Isotherm-Simulated.csv", 6),
    ("Material_Properties.zip", "Material_Properties/Zeo++-Simulated.csv", 3),
    ("KPIs_Simulated.zip", "KPIs_Simulated/Cement_Storage_UK_TSA-dry.csv", 3),
)


class ExtractError(ValueError):
    """The extract, its source or its rights row is not as registered."""


def records(data: bytes) -> list[bytes]:
    """The CSV records of `data`, each with its own bytes and line ending."""
    found: list[bytes] = []
    pending = b""
    for line in data.splitlines(keepends=True):
        pending += line
        if pending.count(b'"') % 2 == 0:
            found.append(pending)
            pending = b""
    if pending:
        raise ExtractError("unbalanced quotes at the end of the file")
    return found


def fields(record: bytes) -> list[str]:
    (row,) = csv.reader(io.StringIO(record.decode("utf-8"), newline=""))
    return row


def select(data: bytes, expected: int) -> bytes:
    """The header of `data` and its rows whose `MOF` is one of `MATERIALS`."""
    header, *rows = records(data)
    at = fields(header).index("MOF")
    kept = [row for row in rows if fields(row)[at] in MATERIALS]
    if len(kept) != expected:
        raise ExtractError(f"{len(kept)} rows of {MATERIALS}, expected {expected}")
    return header + b"".join(kept)


def extract(archives: Path) -> tuple[dict[str, bytes], dict[str, Any]]:
    """The extract's files by member path, and the `SOURCE.json` document."""
    digests: dict[str, dict[str, str]] = {}
    contents: dict[str, bytes] = {}
    for name, pinned in ZENODO_MD5.items():
        data = (archives / name).read_bytes()
        md5 = hashlib.md5(data, usedforsecurity=False).hexdigest()
        if md5 != pinned:
            raise ExtractError(f"{name}: md5 {md5} is not the Zenodo md5 {pinned}")
        digests[name] = {"md5": md5, "sha256": hashlib.sha256(data).hexdigest()}
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for source, member, expected in MEMBERS:
                if source == name:
                    contents[member] = select(archive.read(member), expected)
    document = {
        "source_id": SOURCE_ID,
        "doi": DOI,
        "version": ENTRY["version"],
        "licence": ENTRY["licence_stated"],
        "attribution": ATTRIBUTION,
        "sources_entry": dict(ENTRY),
        "archives": digests,
        "files": {
            member: {"archive": source, "sha256": hashlib.sha256(contents[member]).hexdigest()}
            for source, member, _ in MEMBERS
        },
    }
    return contents, document


def write(archives: Path, directory: Path = EXTRACT) -> None:
    contents, document = extract(archives)
    for member, data in contents.items():
        path = directory / member
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    text = json.dumps(document, indent=2) + "\n"
    (directory / "SOURCE.json").write_bytes(text.encode("utf-8"))


def check_rights(document: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> None:
    """The register has the whole-source row of §1.4 for the extract's `sources` entry."""
    sha = rights.source_sha256(SOURCE_ID, document["sources_entry"])
    found = [
        row
        for row in rows
        if (row["source_id"], row["source_sha256"], row["record_sha256"]) == (SOURCE_ID, sha, None)
    ]
    if not found:
        raise ExtractError(f"the rights register has no whole-source row for {SOURCE_ID} {sha}")
    if (found[-1]["assessment"], found[-1]["conditions"]) != ("permitted", CONDITIONS):
        raise ExtractError(f"the rights row of {SOURCE_ID} is not permitted with §1.4's conditions")


def check(
    archives: Path | None = None,
    directory: Path = EXTRACT,
    rows: Sequence[Mapping[str, Any]] | None = None,
) -> None:
    """PRISMA.A21. Raises `ExtractError`."""
    document = json.loads((directory / "SOURCE.json").read_text(encoding="utf-8"))
    stated = {
        "source_id": SOURCE_ID,
        "doi": DOI,
        "version": ENTRY["version"],
        "licence": ENTRY["licence_stated"],
        "attribution": ATTRIBUTION,
        "sources_entry": dict(ENTRY),
    }
    for key, value in stated.items():
        if document.get(key) != value:
            raise ExtractError(f"SOURCE.json: {key} is not {value!r}")
    if {name: entry["md5"] for name, entry in document["archives"].items()} != ZENODO_MD5:
        raise ExtractError("SOURCE.json: the archives' md5 are not the Zenodo md5")
    members = {member for _, member, _ in MEMBERS}
    if set(document["files"]) != members:
        raise ExtractError("SOURCE.json: files are not the registered members")
    present = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
    if present != members | {"SOURCE.json"}:
        raise ExtractError(f"{directory}: files are {sorted(present)}")
    for member, entry in document["files"].items():
        sha = hashlib.sha256((directory / member).read_bytes()).hexdigest()
        if sha != entry["sha256"]:
            raise ExtractError(f"{member}: SHA-256 {sha} is not SOURCE.json's {entry['sha256']}")
    check_rights(document, rights.repository_rows() if rows is None else rows)
    if archives is not None:
        contents, extracted = extract(archives)
        if document != extracted:
            raise ExtractError("SOURCE.json differs from the one the archives give")
        for member, data in contents.items():
            if (directory / member).read_bytes() != data:
                raise ExtractError(f"{member}: differs from the re-extracted bytes")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify the committed extract")
    parser.add_argument("archives", nargs="?", type=Path, help="directory of the zip files")
    args = parser.parse_args(argv)
    if not args.check and args.archives is None:
        parser.error("writing needs the archives' directory")
    try:
        if not args.check:
            write(args.archives)
        check(args.archives)
    except (ExtractError, OSError, KeyError, zipfile.BadZipFile) as error:
        print(f"prisma_extract: FAIL: {error}")
        return 1
    with_archives = "with archives" if args.archives else "committed bytes only"
    print(f"prisma_extract: PASS ({len(MEMBERS)} files, {with_archives})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
