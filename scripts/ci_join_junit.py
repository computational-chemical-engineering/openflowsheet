"""LINE08-CI-SPLIT: the junit of a CI leg that ran in parts, joined under the leg's own name.

`python scripts/ci_join_junit.py <parts> <out>`: `<parts>` holds one directory per part, as
`actions/download-artifact` lays them, named `...-<k>`. The suites of every `pytest.xml` go under
one `<testsuites>`; `node.xml` is that of part 1. Fails when a part or a file is missing, or when a
test file's cases are in two parts, so that a reader never takes a half for the whole. A file that
is skipped while it is collected is reported by every part, since no part has tests of it to select:
it is kept once.
"""

from __future__ import annotations

import sys
from pathlib import Path
from xml.etree import ElementTree

PARTS = 2


def _key(case: ElementTree.Element) -> tuple[str, str]:
    return case.get("classname", ""), case.get("name", "")


def _drop_repeated_files(found: ElementTree.Element, seen: set[tuple[str, str]]) -> None:
    """Take out of `found` the files skipped at collection (no class name) that are in `seen`."""
    for suite in found.iter("testsuite"):
        for case in suite.findall("testcase"):
            if case.get("classname") or case.find("skipped") is None or _key(case) not in seen:
                continue
            suite.remove(case)
            for count in ("tests", "skipped"):
                suite.set(count, str(int(suite.get(count, "0")) - 1))


def joined(documents: list[bytes]) -> bytes:
    """One junit document with the suites of `documents`. Raises `ValueError` for a case that is in
    two of them."""
    root = ElementTree.Element("testsuites")
    seen: set[tuple[str, str]] = set()
    for data in documents:
        found = ElementTree.fromstring(data)
        if found.find(".//testcase") is None:
            raise ValueError("a part without a testcase")
        _drop_repeated_files(found, seen)
        cases = {_key(case) for case in found.iter("testcase")}
        if seen & cases:
            raise ValueError(f"in two parts: {sorted(seen & cases)[0]}")
        seen |= cases
        root.extend([found] if found.tag == "testsuite" else list(found))
    out: bytes = ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)
    return out


def main(parts: Path, out: Path) -> int:
    found = {path.name.rpartition("-")[2]: path for path in parts.iterdir() if path.is_dir()}
    names = [str(k + 1) for k in range(PARTS)]
    if sorted(found) != names:
        print(f"junit parts found: {sorted(found)}, expected {names}")
        return 1
    try:
        whole = joined([(found[name] / "pytest.xml").read_bytes() for name in names])
        node = (found["1"] / "node.xml").read_bytes()
    except (OSError, ValueError, ElementTree.ParseError) as error:
        print(f"junit parts not joined: {error}")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "pytest.xml").write_bytes(whole)
    (out / "node.xml").write_bytes(node)
    print(f"joined {PARTS} parts: {whole.count(b'<testcase ')} testcases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
