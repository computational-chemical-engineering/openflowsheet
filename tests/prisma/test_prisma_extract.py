"""LINE07-PRISMA-WO4: `scripts/prisma_extract.py --check` (PRISMA.A21) passes on the committed
extract and fails on a changed byte, a wrong digest and a missing rights row."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

from openflowsheet.records import rights

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import prisma_extract  # noqa: E402

MEMBERS = [member for _, member, _ in prisma_extract.MEMBERS]


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    return Path(shutil.copytree(prisma_extract.EXTRACT, tmp_path / "zenodo"))


def test_a21_the_committed_extract_passes(copy: Path) -> None:
    prisma_extract.check()
    prisma_extract.check(directory=copy)
    assert prisma_extract.main(["--check"]) == 0


@pytest.mark.parametrize("member", MEMBERS)
def test_a21_a_changed_byte_fails(copy: Path, member: str) -> None:
    data = (copy / member).read_bytes()
    (copy / member).write_bytes(data[:-3] + bytes([data[-3] ^ 1]) + data[-2:])
    with pytest.raises(prisma_extract.ExtractError, match="SHA-256"):
        prisma_extract.check(directory=copy)


@pytest.mark.parametrize(
    ("path", "match"),
    [
        (("files", MEMBERS[0], "sha256"), "SHA-256"),
        (("archives", "KPIs_Simulated.zip", "md5"), "md5"),
        (("sources_entry", "version"), "sources_entry"),
    ],
)
def test_a21_a_wrong_digest_or_entry_fails(copy: Path, path: tuple[str, ...], match: str) -> None:
    document = json.loads((copy / "SOURCE.json").read_text(encoding="utf-8"))
    node = document
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = "0" * 32
    (copy / "SOURCE.json").write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(prisma_extract.ExtractError, match=match):
        prisma_extract.check(directory=copy)


def test_a21_a_file_outside_the_extract_fails(copy: Path) -> None:
    (copy / "extra.csv").write_bytes(b"a\n")
    with pytest.raises(prisma_extract.ExtractError, match="files are"):
        prisma_extract.check(directory=copy)


def test_a21_a_missing_rights_row_fails() -> None:
    rows = [row for row in rights.repository_rows() if row["source_id"] != prisma_extract.SOURCE_ID]
    with pytest.raises(prisma_extract.ExtractError, match="no whole-source row"):
        prisma_extract.check(rows=rows)
